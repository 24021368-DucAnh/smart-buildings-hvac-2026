"""Scope the existing raw-export auditor to R11 without running any policy.

Sequential CLI only: temporary module profiles are always restored.
"""
from contextlib import contextmanager
from functools import partial
import hashlib
from team_tools import audit_r06_results as inherited
from team_tools import build_kaggle_r11_cpu as builder
from team_tools import run_nmindui_r11 as runner
from team_tools.audit_r11_pilot import reconcile_summary
from team_tools.analyse_r07_windows import csv_rows, partition_pair
from team_tools.benchmark import BenchmarkError

shared=inherited.shared
SUMMARY_MEMBER='r11-summary.json'
AUDIT_SCHEMA='r11-results-audit-v1'
RUNNER_SOURCE='team_tools/run_nmindui_r11.py'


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
    if job.policy==runner.CANDIDATE and not runner.valid_redispatch(d,job.steps):
        raise BenchmarkError(label+': invalid R11 redispatch diagnostics')
    summary=shared.decode_json(job.summary.read_bytes(),label+' evaluator summary')
    rows=csv_rows(job.summary.with_name('reward_components.csv').read_bytes())
    reconcile_summary(summary,rows,job.policy,job.steps)
    return metrics,environment


def verify_results(original,results_zip,source_zip,external_summary,staging):
    verified=original(results_zip,source_zip,external_summary,staging)
    report=shared.decode_json(results_zip.read('raw/report.json'),'R11 raw report')
    summary=shared.decode_json(external_summary,'R11 downloaded summary')
    review={'source_sha':report['source_sha'],
        'status':'REQUIRES_SOURCE_BOUND_USER_TEST_REVIEW',
        'tests':['tests/test_r11_posttrim_redispatch.py','tests/test_r11_packaging.py','tests/test_nmindui_pressure_trim.py'],
        'test_execution_evidence':'SEPARATE_SOURCE_BOUND_RECEIPT_REQUIRED'}
    shared.require_equal(report.get('r11_contract_review_precondition'),review,'R11 source-bound review precondition')
    shared.require_equal(summary.get('r11_contract_review_precondition'),review,'summary R11 review precondition')
    packaging=shared.decode_json(results_zip.read('source-manifest.json'),'R11 source manifest')
    expected={name:hashlib.sha256(source_zip.read(name)).hexdigest() for name in builder.R11_SOURCES}
    shared.require_equal(packaging.get('r11_source_sha256'),expected,'R11 source SHA-256 map')
    for index,case in enumerate(verified['cases']):
        rows=[];weights=[]
        for offset,policy in enumerate(runner.POLICIES,1):
            directory=(f"raw/{summary['experiment_prefix']}-{2*index+offset:03}/results/"
                       f"{case['scenario']}/{policy}")
            arm=shared.decode_json(results_zip.read(directory+'/summary.json'),'R11 arm summary')
            weights.append(tuple(runner.core._number(arm.get(k),k,minimum=0)
                                 for k in ('productivity_weight','energy_weight','carbon_weight')))
            rows.append(csv_rows(results_zip.read(directory+'/reward_components.csv')))
        shared.require_equal(weights[0],weights[1],'paired reward weights differ')
        partition_pair(*rows,weights[0])
    return verified


@contextmanager
def configured_audit(pins):
    settings={'SOURCE_SHA':pins['source_sha'],'SOURCE_ZIP_SHA256':pins['source_zip_sha256'],
        'SOURCE_MANIFEST_SHA256':pins['source_manifest_sha256'],'KAGGLE_WORKSPACE':'.r11-work',
        'SNAPSHOT_BRANCH':'kaggle-r11-snapshot','SUMMARY_MEMBER':SUMMARY_MEMBER,'AUDIT_SCHEMA':AUDIT_SCHEMA,
        'SHARED_MODULES':(*shared.SHARED_MODULES,RUNNER_SOURCE,'team/evaluate_nmindui_r11.py',
                          'team_tools/audit_r11_pilot.py','team_tools/analyse_r07_windows.py'),
        'verify_arm':partial(verify_diagnostic_arm,shared.verify_arm),
        'verify_results':partial(verify_results,shared.verify_results)}
    previous={k:getattr(shared,k) for k in settings}
    with runner.configured_core():
        try:
            vars(shared).update(settings)
            yield
        finally:vars(shared).update(previous)


@contextmanager
def profile():
    settings={'builder':builder,'runner':runner,'SUMMARY_MEMBER':SUMMARY_MEMBER,
        'AUDIT_SCHEMA':AUDIT_SCHEMA,'RUNNER_SOURCE':RUNNER_SOURCE,'configured_audit':configured_audit}
    previous={k:getattr(inherited,k) for k in settings}
    try:
        vars(inherited).update(settings)
        yield
    finally:vars(inherited).update(previous)


def main(argv=None):
    with profile():return inherited.main(argv)

if __name__=='__main__':raise SystemExit(main())
