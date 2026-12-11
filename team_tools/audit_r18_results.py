"""Scope the existing raw-export auditor to R18 without running any policy.

Sequential CLI only: temporary module profiles are always restored.
"""
from contextlib import contextmanager
from functools import partial
import hashlib
from team_tools import audit_r06_results as inherited
from team_tools import build_kaggle_r18_cpu as builder
from team_tools import run_nmindui_r18 as runner
from team_tools.audit_r18_pilot import reconcile_summary
from team_tools.analyse_r07_windows import csv_rows, partition_pair
from team_tools.benchmark import BenchmarkError

shared=inherited.shared
SUMMARY_MEMBER='r18-summary.json'
AUDIT_SCHEMA='r18-results-audit-v1'
RUNNER_SOURCE='team_tools/run_nmindui_r18.py'
MAX_PACKAGE_WALL=14400


def package_pins(original,manifest_path):
    pins=original(manifest_path)
    raw=inherited.read_json_bytes(manifest_path,'local package manifest')
    shared.require_equal(hashlib.sha256(raw).hexdigest(),pins['package_manifest_sha256'],
                         'trusted package manifest bytes')
    manifest=shared.decode_json(raw,'local package manifest')
    protocol=manifest.get('protocol')
    cap=protocol.get('max_wall_seconds') if isinstance(protocol,dict) else None
    if type(cap) is not int or not 1<=cap<=MAX_PACKAGE_WALL:
        raise BenchmarkError('invalid R18 trusted package wall budget cap')
    return {**pins,'max_wall_seconds_cap':cap}


def verify_diagnostic_arm(verify_arm,job,*args):
    metrics,environment=verify_arm(job,*args)
    d=metrics['diagnostics'];label=job.directory.name
    keys=('occupancy_ahu_on_steps','occupancy_ahu_off_steps','on_plans','eligible_plans','trimmed_plans')
    if any(type(d.get(k)) is not int for k in keys):raise BenchmarkError(label+': invalid trim counts')
    on,off,plans,eligible,trimmed=(d[k] for k in keys)
    if off<0 or not 0<=trimmed<=eligible<=plans==on:raise BenchmarkError(label+': inconsistent trim counts')
    before,after,error=(runner.core._number(d.get(k),k,minimum=0)
                        for k in ('modeled_fan_Wh_before','modeled_fan_Wh_after','max_flow_relative_error'))
    if after>before or error>2e-6:raise BenchmarkError(label+': invalid airflow diagnostics')
    if job.policy==runner.CANDIDATE and not runner.valid_rearm(d,job.steps):
        raise BenchmarkError(label+': invalid R18 rearm diagnostics')
    summary=shared.decode_json(job.summary.read_bytes(),label+' evaluator summary')
    rows=csv_rows(job.summary.with_name('reward_components.csv').read_bytes())
    reconcile_summary(summary,rows,job.policy,job.steps)
    return metrics,environment


def verify_results(original,wall_cap,results_zip,source_zip,external_summary,staging):
    summary=shared.decode_json(external_summary,'R18 downloaded summary')
    runtime=summary.get('runtime')
    budget=runtime.get('max_wall_seconds') if isinstance(runtime,dict) else None
    if type(budget) is not int or not 1<=budget<=wall_cap:
        raise BenchmarkError('invalid R18 runtime wall budget')
    members=shared.archive_members(results_zip)
    driver=shared.decode_json(shared.read_member(results_zip,members,'raw/driver.json'),'R18 raw driver')
    driver_budget=driver.get('max_wall_seconds')
    if type(driver_budget) is not int or driver_budget!=budget:
        raise BenchmarkError('R18 driver/runtime wall budget mismatch')
    previous_wall=runner.core.MAX_WALL
    try:
        runner.core.MAX_WALL=budget
        verified=original(results_zip,source_zip,external_summary,staging)
    finally:
        runner.core.MAX_WALL=previous_wall
    report=shared.decode_json(results_zip.read('raw/report.json'),'R18 raw report')
    summary=shared.decode_json(external_summary,'R18 downloaded summary')
    review={'source_sha':report['source_sha'],
        'status':'REQUIRES_SOURCE_BOUND_USER_TEST_REVIEW',
        'tests':['tests/test_r18_occupancy_rearm.py','tests/test_r18_packaging.py','tests/test_nmindui_pressure_trim.py'],
        'test_execution_evidence':'SEPARATE_SOURCE_BOUND_RECEIPT_REQUIRED'}
    shared.require_equal(report.get('r18_contract_review_precondition'),review,'R18 source-bound review precondition')
    shared.require_equal(summary.get('r18_contract_review_precondition'),review,'summary R18 review precondition')
    packaging=shared.decode_json(results_zip.read('source-manifest.json'),'R18 source manifest')
    expected={name:hashlib.sha256(source_zip.read(name)).hexdigest() for name in builder.R18_SOURCES}
    shared.require_equal(packaging.get('r18_source_sha256'),expected,'R18 source SHA-256 map')
    for index,case in enumerate(verified['cases']):
        rows=[];weights=[]
        for offset,policy in enumerate(runner.POLICIES,1):
            directory=(f"raw/{summary['experiment_prefix']}-{2*index+offset:03}/results/"
                       f"{case['scenario']}/{policy}")
            arm=shared.decode_json(results_zip.read(directory+'/summary.json'),'R18 arm summary')
            weights.append(tuple(runner.core._number(arm.get(k),k,minimum=0)
                                 for k in ('productivity_weight','energy_weight','carbon_weight')))
            rows.append(csv_rows(results_zip.read(directory+'/reward_components.csv')))
        shared.require_equal(weights[0],weights[1],'paired reward weights differ')
        partition_pair(*rows,weights[0])
    return verified


@contextmanager
def configured_audit(pins):
    settings={'SOURCE_SHA':pins['source_sha'],'SOURCE_ZIP_SHA256':pins['source_zip_sha256'],
        'SOURCE_MANIFEST_SHA256':pins['source_manifest_sha256'],'KAGGLE_WORKSPACE':'.r18-work',
        'SNAPSHOT_BRANCH':'kaggle-r18-snapshot','SUMMARY_MEMBER':SUMMARY_MEMBER,'AUDIT_SCHEMA':AUDIT_SCHEMA,
        'SHARED_MODULES':(*shared.SHARED_MODULES,*builder.R18_SOURCES,
                          'team_tools/audit_r18_pilot.py','team_tools/analyse_r07_windows.py'),
        'verify_arm':partial(verify_diagnostic_arm,shared.verify_arm),
        'verify_results':partial(verify_results,shared.verify_results,pins['max_wall_seconds_cap'])}
    previous={k:getattr(shared,k) for k in settings}
    with runner.configured_core():
        try:
            vars(shared).update(settings)
            yield
        finally:vars(shared).update(previous)


@contextmanager
def profile():
    settings={'builder':builder,'runner':runner,'SUMMARY_MEMBER':SUMMARY_MEMBER,
        'package_pins':partial(package_pins,inherited.package_pins),
        'AUDIT_SCHEMA':AUDIT_SCHEMA,'RUNNER_SOURCE':RUNNER_SOURCE,'configured_audit':configured_audit}
    previous={k:getattr(inherited,k) for k in settings}
    try:
        vars(inherited).update(settings)
        yield
    finally:vars(inherited).update(previous)


def main(argv=None):
    with profile():return inherited.main(argv)

if __name__=='__main__':raise SystemExit(main())
