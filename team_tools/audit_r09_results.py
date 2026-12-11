"""Scope the existing raw-export auditor to R09 without running any policy.

Sequential CLI only: temporary module profiles are always restored.
"""
from contextlib import contextmanager
from functools import partial
from team_tools import audit_r06_results as inherited
from team_tools import build_kaggle_r09_cpu as builder
from team_tools import run_nmindui_r09 as runner
from team_tools.benchmark import BenchmarkError

shared=inherited.shared
SUMMARY_MEMBER='r09-summary.json'
AUDIT_SCHEMA='r09-results-audit-v1'
RUNNER_SOURCE='team_tools/run_nmindui_r09.py'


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
    if job.policy==runner.CANDIDATE and not runner.valid_prestart(d,job.steps):
        raise BenchmarkError(label+': invalid R09 zonal target diagnostics')
    return metrics,environment


def verify_results(original,results_zip,source_zip,external_summary,staging):
    verified=original(results_zip,source_zip,external_summary,staging)
    report=shared.decode_json(results_zip.read('raw/report.json'),'R09 raw report')
    summary=shared.decode_json(external_summary,'R09 downloaded summary')
    review=report.get('r09_contract_review_precondition')
    shared.require_fields(review,{'source_sha':report['source_sha'],
        'status':'REQUIRES_SOURCE_BOUND_USER_TEST_REVIEW',
        'tests':['tests/test_r09_zonal_prestart.py','tests/test_r09_packaging.py','tests/test_nmindui_pressure_trim.py'],
        'test_execution_evidence':'SEPARATE_SOURCE_BOUND_RECEIPT_REQUIRED'},'R09 source-bound review precondition')
    shared.require_equal(summary.get('r09_contract_review_precondition'),review,'summary R09 review precondition')
    return verified


@contextmanager
def configured_audit(pins):
    settings={'SOURCE_SHA':pins['source_sha'],'SOURCE_ZIP_SHA256':pins['source_zip_sha256'],
        'SOURCE_MANIFEST_SHA256':pins['source_manifest_sha256'],'KAGGLE_WORKSPACE':'.r09-work',
        'SNAPSHOT_BRANCH':'kaggle-r09-snapshot','SUMMARY_MEMBER':SUMMARY_MEMBER,'AUDIT_SCHEMA':AUDIT_SCHEMA,
        'SHARED_MODULES':(*shared.SHARED_MODULES,RUNNER_SOURCE,'team/evaluate_nmindui_r09.py'),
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
