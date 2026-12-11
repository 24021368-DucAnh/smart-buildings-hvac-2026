"""R04/R07 paired comparison; importing this module starts no experiment."""
from contextlib import contextmanager
from functools import partial
import math
from team_tools import run_nmindui_pressure as core

BASELINE='team3_flow_pressure_r04'
CANDIDATE='team3_demand_water_reset_r07'
POLICIES=(BASELINE,CANDIDATE)
HELPER='team.evaluate_nmindui_r07'
BOOTSTRAP=core.rb.EVALUATOR_BOOTSTRAP.replace("runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
                                           f"runpy.run_module('{HELPER}', run_name='__main__')")
EXTRA_SOURCE=('team/evaluate_nmindui_r07.py','team_tools/run_nmindui_r07.py')
COUNT_KEYS=('r07_flag_enabled','r07_decisions','r07_heating_decisions','r07_lowered_steps',
    'r07_infeasible_steps','r07_idle_steps','r07_missing_water_steps','r07_capture_errors',
    'r07_metadata_errors','r07_bound_violations')
FLOAT_KEYS=('r07_target_reduction_k_sum','r07_max_target_reduction_k',
    'r07_max_target_increase_k','r07_max_predicted_pressure_excess')
GATE_KEYS=frozenset(('relative_mean_loss_reduction','per_case_total_loss_regression',
    'per_case_comfort_regression','activation','source_and_input_provenance','water_reset_contract'))


def valid_reset(d,steps=None):
    if any(type(d.get(k)) is not int or d[k]<0 for k in COUNT_KEYS):return False
    if any(type(d.get(k)) not in (int,float) or not math.isfinite(d[k]) or d[k]<0 for k in FLOAT_KEYS):return False
    n,h,l=(d[k] for k in ('r07_decisions','r07_heating_decisions','r07_lowered_steps'))
    if (d['r07_flag_enabled']!=1 or not 0<=l<=h<=n or (steps is not None and n!=steps)
        or d['r07_idle_steps']+h+d['r07_missing_water_steps']!=n
        or d['r07_infeasible_steps']>h
        or l+d['r07_infeasible_steps']>h
        or any(d[k] for k in ('r07_capture_errors','r07_metadata_errors','r07_bound_violations'))
        or d['r07_max_target_increase_k']!=0 or d['r07_max_predicted_pressure_excess']>1e-9
        or d['r07_max_target_reduction_k']>18.+1e-4):return False
    total,maximum=d['r07_target_reduction_k_sum'],d['r07_max_target_reduction_k']
    return ((l==0 and total==maximum==0) or
            (l>0 and 0<maximum<=total<=(18.+1e-4)*l+1e-8 and total<=maximum*l+1e-8))


def _diagnostics(original,payload,job,bindings):
    d=original(payload,job,bindings)
    if job.policy==CANDIDATE and not valid_reset(d,job.steps):raise core.BenchmarkError('invalid R07 water reset diagnostics')
    return d


def _report(original,driver,complete,selected,assembled):
    r=original(driver,complete,selected,assembled)
    diagnostics=[row['candidate']['diagnostics'] for row in r['rows']]
    activated=any(d.get('r07_lowered_steps',0)>0 for d in diagnostics)
    r['activation_observed']=activated
    r['r07_contract_review_precondition']={'source_sha':r.get('source_sha'),
        'status':'REQUIRES_SOURCE_BOUND_USER_TEST_REVIEW',
        'tests':['tests/test_r07_water_reset.py','tests/test_r07_packaging.py','tests/test_nmindui_pressure_trim.py'],
        'execution_by_agent':'NOT_RUN'}
    if r.get('gates') is not None:
        r['gates']['activation']=activated
        r['gates']['water_reset_contract']=bool(diagnostics) and all(valid_reset(d,r['steps']) for d in diagnostics)
        r['status']='ELIGIBLE_FOR_REVIEW' if all(r['gates'].values()) else 'KEEP_R04'
    elif r['status']=='KEEP_R01':r['status']='KEEP_R04'
    if r.get('driver_status')=='SUCCEEDED_SMOKE':
        r['status']='PREFLIGHT_ONLY' if activated else 'INSUFFICIENT_OPPORTUNITY'
    return r


@contextmanager
def configured_core():
    settings=dict(BASELINE=BASELINE,CANDIDATE=CANDIDATE,POLICIES=POLICIES,HELPER=HELPER,
        BOOTSTRAP=BOOTSTRAP,EXTRA_SOURCE=core.EXTRA_SOURCE+EXTRA_SOURCE,
        _report=partial(_report,core._report),_diagnostics=partial(_diagnostics,core._diagnostics),__doc__=__doc__)
    previous={k:getattr(core,k) for k in settings}
    try:
        vars(core).update(settings)
        yield
    finally:vars(core).update(previous)

def main(argv=None):
    with configured_core():return core.main(argv)

if __name__=='__main__':raise SystemExit(main())
