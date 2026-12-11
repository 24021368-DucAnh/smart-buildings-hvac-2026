"""Frozen R04/R09 full comparison; no experiment on import."""
from contextlib import contextmanager
from functools import partial
from team_tools import run_nmindui_pressure as core

BASELINE='team3_flow_pressure_r04'
CANDIDATE='team3_zonal_prestart_r09'
POLICIES=(BASELINE,CANDIDATE)
HELPER='team.evaluate_nmindui_r09'
BOOTSTRAP=core.rb.EVALUATOR_BOOTSTRAP.replace("runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')")
EXTRA_SOURCE=('team/evaluate_nmindui_r09.py','team_tools/run_nmindui_r09.py')
GATE_KEYS=frozenset(('relative_mean_loss_reduction','per_case_total_loss_regression',
    'per_case_comfort_regression','activation','source_and_input_provenance','zonal_prestart_contract'))

def valid_prestart(d,steps=None):
    keys=('r09_flag_enabled','r09_zone_count','r09_decisions','r09_preheat_steps',
          'r09_changed_steps','r09_delayed_zone_steps','r09_target_errors')
    if any(type(d.get(k)) is not int or d[k]<0 for k in keys):return False
    n,p,c,z=(d[k] for k in ('r09_decisions','r09_preheat_steps','r09_changed_steps','r09_delayed_zone_steps'))
    return (d['r09_flag_enabled']==1 and d['r09_zone_count']>0 and d['r09_target_errors']==0
        and 0<=c<=p<=n and c<=z<=c*d['r09_zone_count'] and (steps is None or n==steps))

def _diagnostics(original,payload,job,bindings):
    d=original(payload,job,bindings)
    if job.policy==CANDIDATE and not valid_prestart(d,job.steps):raise core.BenchmarkError('invalid R09 target diagnostics')
    return d

def _report(original,driver,complete,selected,assembled):
    r=original(driver,complete,selected,assembled)
    ds=[x['candidate']['diagnostics'] for x in r['rows']]
    activated=any(d.get('r09_changed_steps',0)>0 for d in ds)
    r['activation_observed']=activated
    r['r09_contract_review_precondition']={'source_sha':r.get('source_sha'),
        'status':'REQUIRES_SOURCE_BOUND_USER_TEST_REVIEW',
        'tests':['tests/test_r09_zonal_prestart.py','tests/test_r09_packaging.py','tests/test_nmindui_pressure_trim.py'],
        'test_execution_evidence':'SEPARATE_SOURCE_BOUND_RECEIPT_REQUIRED'}
    if r.get('gates') is not None:
        r['gates']['activation']=activated
        r['gates']['zonal_prestart_contract']=bool(ds) and all(valid_prestart(d,r['steps']) for d in ds)
        r['status']='ELIGIBLE_FOR_REVIEW' if all(r['gates'].values()) else 'KEEP_R04'
    elif r['status']=='KEEP_R01':r['status']='KEEP_R04'
    if r.get('driver_status')=='SUCCEEDED_SMOKE':r['status']='PREFLIGHT_ONLY' if activated else 'INSUFFICIENT_OPPORTUNITY'
    return r

@contextmanager
def configured_core():
    settings=dict(BASELINE=BASELINE,CANDIDATE=CANDIDATE,POLICIES=POLICIES,HELPER=HELPER,
        BOOTSTRAP=BOOTSTRAP,EXTRA_SOURCE=core.EXTRA_SOURCE+EXTRA_SOURCE,
        _report=partial(_report,core._report),_diagnostics=partial(_diagnostics,core._diagnostics),__doc__=__doc__)
    previous={k:getattr(core,k) for k in settings}
    try:
        vars(core).update(settings);yield
    finally:vars(core).update(previous)

def main(argv=None):
    with configured_core():return core.main(argv)

if __name__=='__main__':raise SystemExit(main())
