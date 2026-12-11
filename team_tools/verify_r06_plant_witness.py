"""User-run synthetic dispatcher verifier, not a simulator/benchmark.

Calls unmodified frozen _dispatch/_rank_candidates on injected same-state
inputs and the complete native grid. Constructor/observer/_targets/history
reachability and actual plant meters are NOT established by this experiment.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform

import numpy as np
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.guarded_rank import Team3ComponentGuardPolicy
from team.research.nmindui_20261209.rank_trim import _running_pressure_after_trim

ROOT=Path(__file__).resolve().parents[1]
PINS=ROOT/'team/research/nmindui_20261209/R06_WITNESS_POLICY_PINS.json'
SCOPE='SYNTHETIC_DISPATCHER_INPUTS_NOT_EPISODE_REACHABILITY'


def source_pins():
    pins=json.loads(PINS.read_text(encoding='utf-8'))
    for name,expected in pins['canonical_lf_sha256'].items():
        actual=hashlib.sha256((ROOT/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
        if actual!=expected: raise ValueError('Frozen source changed: '+name)
    return pins


def compose_plant(coil,supply,water):
    """Transcribe the source's current-step pump/boost-event formulas only."""
    coil=np.asarray(coil,dtype=float);supply=np.asarray(supply,dtype=float)
    coefficient=Team3ComponentGuardPolicy.COIL_WK
    want=coil/(coefficient*np.maximum(water-supply,1.))
    pressure=float(np.clip(np.max(want)**2*1.03,0.,20.)) if np.any(coil>1.) else 0.
    return {'pressure':pressure,'max_want':float(np.max(want)),
            'pump_on':bool(pressure>0.),'boost_threshold_crossed':bool(pressure>9.)}


class TracedR06(Team3ComponentGuardPolicy):
    def _rank_candidates(self,p,r,dampers,air,chiller,coil,miss,cost_off):
        # Do not change or filter any candidate before the real R06 selector.
        best=super()._rank_candidates(p,r,dampers,air,chiller,coil,miss,cost_off)
        fan0=air/self.AIR_WK*np.maximum(p,self.PRESSURE_FLOOR)/self.FAN_EFFICIENCY*(2.-r)
        pressure1=_running_pressure_after_trim(p,dampers,self.PRESSURE_FLOOR)
        fan1=air/self.AIR_WK*pressure1/self.FAN_EFFICIENCY*(2.-r)
        native=self.ELECTRIC_WEIGHT*(fan0+chiller)+coil.sum(axis=1)+self.COMFORT_W_PER_K*miss.sum(axis=1)
        post=self.ELECTRIC_WEIGHT*(fan1+chiller)+coil.sum(axis=1)+self.COMFORT_W_PER_K*miss.sum(axis=1)
        i0=int(np.argmin(native));i0=None if cost_off<=native[i0] else i0
        self.trace={'best':best,'baseline':i0,'fan':fan1.copy(),'chiller':chiller.copy(),
                    'coil':coil.copy(),'miss':miss.copy(),'dampers':dampers.copy(),'cost_off':float(cost_off)}
        self.rows=[{'index':i,'p':float(p[i]),'s':float(self.grid_s[i]),'r':float(r[i]),
                    'post_pressure':float(pressure1[i]),'native_cost':float(native[i]),'post_cost':float(post[i]),
                    'post_fan':float(fan1[i]),'chiller':float(chiller[i]),
                    'coil':coil[i].tolist(),'miss':miss[i].tolist(),
                    'selected_by_r06':i==best,'native_reference':i==i0} for i in range(len(p))]
        return best


def make_dispatch_state(cls,g0):
    """Inject fields used by _dispatch, explicitly bypassing the constructor.

    This is a method-level constructed state, not a captured real episode.
    Area/gain/coupling remain inside the inherited observer gain bounds.
    """
    policy=cls.__new__(cls)
    policy.nz=11;policy.area=np.full(11,1000.)
    policy.gain0=policy.STEP_SECONDS/(policy.ZONE_J_PER_M2K*policy.area)
    policy.gain=np.full(11,1./8192.)
    policy.coupling=policy.MASS_W_PER_M2K*policy.area
    if not np.all((policy.gain>=.35*policy.gain0)&(policy.gain<=3.*policy.gain0)):
        raise ValueError('Gain outside inherited bounds')
    policy.last_flow=np.array([7.4]+[.1]*10)
    p,s,r=np.meshgrid(policy.PRESSURES,policy.SETPOINTS,policy.RECIRCULATIONS,indexing='ij')
    policy.grid_p,policy.grid_s,policy.grid_r=p.ravel(),s.ravel(),r.ravel()
    policy.pressure_trim_enabled=True;policy.ranking_trim_enabled=True
    for key in ('on_plans','eligible_plans','trimmed_plans','modeled_fan_Wh_before',
                'modeled_fan_Wh_after','max_flow_relative_error','rank_evaluations',
                'rank_changed','off_to_on',*Team3ComponentGuardPolicy.GUARD_KEYS):
        setattr(policy,key,0)
    return policy


def serial_plan(plan):
    return {key:value.tolist() if isinstance(value,np.ndarray) else value for key,value in plan.items()}


def probe(*,g0=832.5):
    if not math.isfinite(g0) or g0<=0: raise ValueError('g0 must be positive and finite')
    pins=source_pins()
    baseline=make_dispatch_state(Team3FlowPreservingPressurePolicy,g0)
    candidate=make_dispatch_state(TracedR06,g0)
    temp=np.array([285.]+[306.]*10);mass=temp.copy()
    low=np.full(11,293.);high=np.full(11,305.25)
    need_low_cold=12.*g0;need_high_hot=-(305.25-285.)*(10.*g0)
    load=np.empty(11)
    load[0]=(low[0]-temp[0])/baseline.gain[0]+baseline.coupling[0]*(low[0]-mass[0])-need_low_cold
    load[1:]=(high[1:]-temp[1:])/baseline.gain[1:]+baseline.coupling[1:]*(high[1:]-mass[1:])-need_high_hot
    rated=g0/(baseline.AIR_WK*baseline.DAMPER_FLOOR*math.sqrt(200./baseline.DESIGN_PRESSURE))
    max_flow=np.full(11,rated)
    outside=(285.-.25*287.5)/.75;water=330.
    args=(np.arange(11),temp,low,high,load,mass,outside,water,max_flow,True)
    before=[a.copy() if isinstance(a,np.ndarray) else a for a in args]
    b=baseline._dispatch(*args);c=candidate._dispatch(*args)
    inputs_unchanged=all(np.array_equal(a,v) if isinstance(a,np.ndarray) else a==v for a,v in zip(args,before))
    trace=getattr(candidate,'trace',None);rows=getattr(candidate,'rows',[])
    bi=trace['baseline'] if trace else None;ci=trace['best'] if trace else None
    changed=bi is not None and ci is not None and bi!=ci
    guard=bool(changed and trace['fan'][ci]<=trace['fan'][bi]
        and trace['chiller'][ci]<=trace['chiller'][bi]
        and np.all(trace['coil'][ci]<=trace['coil'][bi]) and np.all(trace['miss'][ci]<=trace['miss'][bi]))
    # Bind the computed native argmin back to the actual R04 returned plan.
    matches=bool(bi is not None and b['run']==1 and np.array_equal(b['coil'],trace['coil'][bi])
                 and float(b['recirc'])==rows[bi]['r'] and float(b['setpoint'])==rows[bi]['s']
                 and math.isclose(float(b['pressure']),rows[bi]['post_pressure'],rel_tol=1e-12,abs_tol=1e-12)
                 and math.isclose(float(b['miss']),float(trace['miss'][bi].sum()),rel_tol=1e-12,abs_tol=1e-12))
    bp=compose_plant(b['coil'],b['supply'],water);cp=compose_plant(c['coil'],c['supply'],water)
    pressure_up=cp['pressure']>bp['pressure']
    new_boost=cp['boost_threshold_crossed'] and not bp['boost_threshold_crossed']
    confirmed=bool(changed and guard and matches and inputs_unchanged and len(rows)==360
                   and b['run']==c['run']==1 and pressure_up and new_boost)
    result={'status':'FOUND_DISPATCHER_LEVEL' if confirmed else 'NOT_CONFIRMED','scope':SCOPE,
        'source':pins,'runtime':{'python':platform.python_version(),'numpy':np.__version__,
                               'numpy_matches_kaggle_pin':np.__version__=='2.0.2'},
        'state_injection':'__new__ fields for _dispatch; constructor/_targets/_observe/get_action/history NOT replayed',
        'plant_validation':'Exact source formula transcription; full _decide/physical plant NOT executed',
        'boost_condition':'Pressure crosses 9 only. Actual boost_until update requires water_slot; metadata/_decide not replayed.',
        'g0':g0,'native_grid_rows':len(rows),'native_reference_index':bi,'r06_selected_index':ci,
        'native_reference_matches_r04_plan':matches,'inputs_unchanged':inputs_unchanged,
        'r06_changed_native_winner':changed,'guard_all_components_nonincreasing':guard,
        'baseline_plant':bp,'candidate_plant':cp,'pressure_increased':pressure_up,'new_boost_threshold_crossing':new_boost,
        'baseline_plan':serial_plan(b),'candidate_plan':serial_plan(c),
        'input':{'temp':temp.tolist(),'mass':mass.tolist(),'low':low.tolist(),'high':high.tolist(),
                 'load':load.tolist(),'gain':baseline.gain.tolist(),'coupling':baseline.coupling.tolist(),
                 'last_flow':baseline.last_flow.tolist(),'max_flow':max_flow.tolist(),'water':water,'outside':outside},
        'diagnostics':{key:getattr(candidate,key) for key in ('rank_changed','off_to_on',*candidate.GUARD_KEYS)},
        'limitations':['Not a real scenario or whole-controller reachable history.','No simulator, score, energy/carbon savings or episode safety claim.',
                       'Exact float guard/argmin outcome applies to recorded runtime.']}
    return result,rows


def write_probe(output,*,g0=832.5):
    output=Path(output)
    if output.exists() or output.is_symlink(): raise FileExistsError(output)
    result,rows=probe(g0=g0)
    output.mkdir(parents=True,exist_ok=False)
    for name,data in (('witness.json',result),('grid_rows.json',rows)):
        (output/name).write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--g0',type=float,default=832.5)
    args=parser.parse_args(argv)
    result=write_probe(args.output,g0=args.g0)
    print(result['status']+' | '+str(args.output/'witness.json'))
    return 0 if result['status']=='FOUND_DISPATCHER_LEVEL' else 2


if __name__=='__main__':
    raise SystemExit(main())
