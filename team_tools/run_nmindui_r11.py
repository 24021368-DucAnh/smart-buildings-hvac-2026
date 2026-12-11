"""Frozen R04/R11 full comparison; no experiment on import."""
from contextlib import contextmanager
from functools import partial
from team_tools import run_nmindui_pressure as core

BASELINE='team3_flow_pressure_r04'
CANDIDATE='team3_posttrim_redispatch_r11'
POLICIES=(BASELINE,CANDIDATE)
HELPER='team.evaluate_nmindui_r11'
BOOTSTRAP=core.rb.EVALUATOR_BOOTSTRAP.replace("runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')")
EXTRA_SOURCE=('team/evaluate_nmindui_r11.py','team_tools/run_nmindui_r11.py')
GATE_KEYS=frozenset(('relative_mean_loss_reduction','per_case_total_loss_regression',
    'per_case_comfort_regression','activation','source_and_input_provenance','posttrim_redispatch_contract'))

def valid_redispatch(d,steps=None):
    import math
    counts=('r11_flag_enabled','r11_group_count','r11_decisions','r11_dispatches',
        'r11_eligible_plans','r11_refined_plans','r11_errors','r11_max_extra_grid_rows')
    if any(type(d.get(k)) is not int or d[k]<0 for k in counts):return False
    n,g,dispatch,eligible,refined=(d[k] for k in ('r11_decisions','r11_group_count','r11_dispatches','r11_eligible_plans','r11_refined_plans'))
    floats=('r11_electric_w_before_sum','r11_electric_w_after_sum','r11_coil_w_before_sum',
        'r11_coil_w_after_sum','r11_max_miss_increase_k','r11_max_coil_increase_w',
        'r11_max_flow_increase_w_per_k','r11_max_pressure_increase_pa')
    if any(type(d.get(k)) not in (int,float) or not math.isfinite(d[k]) or d[k]<0 for k in floats):return False
    eb,ea,qb,qa=(d[k] for k in floats[:4])
    if (d['r11_flag_enabled']!=1 or g<1 or dispatch!=n*g or not 0<=refined<=eligible<=dispatch
        or d['r11_errors']!=0 or d['r11_max_extra_grid_rows']!=(1 if eligible else 0)
        or (steps is not None and n!=steps) or d.get('trimmed_plans')!=eligible
        or ea>eb+1e-5 or qa>qb+1e-5 or any(d[k]>1e-8 for k in floats[4:])):return False
    return ((refined==0 and eb==ea and qb==qa) or (refined>0 and (ea<eb or qa<qb)))

def _diagnostics(original,payload,job,bindings):
    d=original(payload,job,bindings)
    if job.policy==CANDIDATE and not valid_redispatch(d,job.steps):raise core.BenchmarkError('invalid R11 target diagnostics')
    return d

def _report(original,driver,complete,selected,assembled):
    r=original(driver,complete,selected,assembled)
    ds=[x['candidate']['diagnostics'] for x in r['rows']]
    activated=any(d.get('r11_refined_plans',0)>0 for d in ds)
    r['activation_observed']=activated
    r['r11_contract_review_precondition']={'source_sha':r.get('source_sha'),
        'status':'REQUIRES_SOURCE_BOUND_USER_TEST_REVIEW',
        'tests':['tests/test_r11_posttrim_redispatch.py','tests/test_r11_packaging.py','tests/test_nmindui_pressure_trim.py'],
        'test_execution_evidence':'SEPARATE_SOURCE_BOUND_RECEIPT_REQUIRED'}
    if r.get('gates') is not None:
        r['gates']['activation']=activated
        r['gates']['posttrim_redispatch_contract']=bool(ds) and all(valid_redispatch(d,r['steps']) for d in ds)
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
