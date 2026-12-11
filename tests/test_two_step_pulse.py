"""R14 two-step feasibility, lifecycle and notebook/source checks."""

import json

import numpy as np
import pytest

from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.two_step_pulse import Team3TwoStepPulsePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout, _dispatch_args


def _toy():
    meta,obs,_=_layout([[1,2,3]])
    policy=Team3TwoStepPulsePolicy(meta)
    policy.gain[:]=.002
    policy.coupling[:]=10.
    policy.pulse_eligible[:]=True
    args=list(_dispatch_args())
    args[1]=np.array([293.,295.,295.5])
    args[4]=np.array([-100.,0.,0.])
    args[5]=args[1].copy()
    return policy,args,obs


def test_selected_pulse_predicts_two_comfortable_steps_and_preserves_state():
    policy,args,_=_toy()
    flow=policy.last_flow
    gain,mass=policy.gain.copy(),args[5].copy()
    chosen=policy._dispatch(*args)
    assert policy.pulse_selected_plans==1
    assert policy.pulse_predicted_saved_W_steps>0.
    group,temp,low,high,load,thermal_mass=args[:6]
    g,c=policy.gain[group],policy.coupling[group]
    first=(temp+g*(chosen['coil']+chosen['conductance']*chosen['supply']+c*thermal_mass+load))/(1+g*(chosen['conductance']+c))
    new_mass=thermal_mass+policy.MASS_RATE*(first-thermal_mass)
    second=(first+g*(load+c*new_mass))/(1+g*c)
    assert np.all((first>=low)&(first<=high))
    assert np.all((second>=low)&(second<=high))
    assert chosen['miss']==0.
    assert policy.on_plans==1
    assert policy.last_flow is flow
    np.testing.assert_array_equal(policy.gain,gain)
    np.testing.assert_array_equal(args[5],mass)


def test_no_pulse_during_startup_released_rooms_or_end_of_schedule():
    meta,obs,_=_layout([[1,2,3]])
    p=Team3TwoStepPulsePolicy(meta)
    for hour in (6.5,18.9):
        p._targets(obs,np.full(3,294.),hour,0)
        assert not p.pulse_eligible.any()
    p._targets(obs,np.full(3,294.),12.,0)
    assert p.pulse_eligible.all()
    p.sense_dead=False
    p.leaving=True
    p.released[1]=True
    p._targets(obs,np.full(3,294.),12.,0)
    assert not p.pulse_eligible[1]


def test_hypothetical_return_flow_restored_on_error(monkeypatch):
    p,args,_=_toy()
    first=Team3HeatBalancePolicy._dispatch(p,*args)
    previous=p.last_flow
    def fail(*args):
        raise RuntimeError('forecast failed')
    monkeypatch.setattr(Team3HeatBalancePolicy,'_dispatch',fail)
    group,temp,low,high,load,mass,outside,water,max_flow,_=args
    with pytest.raises(RuntimeError,match='forecast failed'):
        p._next_baseline_cost(group,temp,mass,low,high,load,outside,water,max_flow,first)
    assert p.last_flow is previous


def test_flag_off_preserves_r04_actions_and_online_state():
    meta,obs,_=_layout([[1,2,3],[4,5]])
    base=Team3FlowPreservingPressurePolicy(meta)
    p=Team3TwoStepPulsePolicy(meta,pulse_enabled=False)
    for _ in range(2):
        base.reset()
        p.reset()
        for _ in range(8):
            a,b=base.get_action(obs),p.get_action(obs)
            for key in a:
                np.testing.assert_array_equal(a[key],b[key])
            np.testing.assert_array_equal(base.gain,p.gain)
            np.testing.assert_array_equal(base.mass,p.mass)
            assert base.k==p.k
        assert p.pulse_evaluations==0
        assert p.last_action is not None
    p.reset()
    assert p.last_action is None


def test_lookahead_does_not_add_learner_updates(monkeypatch):
    meta,obs,_=_layout([[1,2,3]])
    p=Team3TwoStepPulsePolicy(meta)
    original=p._observe
    calls=[]
    def observe(reading):
        calls.append(reading.copy())
        return original(reading)
    monkeypatch.setattr(p,'_observe',observe)
    p.k=24
    for _ in range(8):
        p.get_action(obs)
    assert len(calls)==8
    assert p.k==32
    assert len(p.applied)==4
    assert p.stats.get('guarded_steps',0)==0


def test_r14_embedded_policy_matches_local_with_planning_active(tmp_path):
    m=builder.build(tmp_path/'package',policy='r14')
    n=json.loads((tmp_path/'package'/m['notebook']).read_bytes())
    scope={}
    for cell in n['cells']:
        if cell['cell_type']=='code' and cell['id'] not in ('bootstrap','official-server'):
            exec(compile(''.join(cell['source']),cell['id'],'exec'),scope)
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3TwoStepPulsePolicy(meta),scope['Team3TwoStepPulsePolicy'](meta)
    for p in (a,b):
        p.k=24
    for _ in range(16):
        x,y=a.get_action(obs),b.get_action(obs)
        for key in x:
            np.testing.assert_array_equal(x[key],y[key])
    assert a.pulse_evaluations>0
    assert a.stats.get('guarded_steps',0)==0


def test_shared_pump_marginal_cost_includes_other_groups_without_mutating_record():
    from smart_buildings.smart_control.simulator.pump import WaterPump
    meta,_,_=_layout([[1,2,3],[4,5]])
    p=Team3TwoStepPulsePolicy(meta)
    heat=np.array([1000.,2000.,1000.,17500.,14000.])
    supply=np.full(5,290.)
    p.applied=[(np.zeros(5),supply.copy(),heat.copy(),True,np.full(5,294.))]
    before=p.applied[-1][2].copy()
    plan={'coil':np.array([20000.,12000.,5000.]),'supply':np.full(3,290.)}
    group=np.arange(3)
    others=heat.copy()
    others[group]=0.
    combined=others.copy()
    combined[group]=plan['coil']
    def real_power(duty):
        want=duty/(p.COIL_WK*(332.-supply))
        pressure=min(20.,1.03*float(want.max())**2)
        flow=p.COIL_WK/(4180.*1000.)*np.minimum(want,np.sqrt(pressure)).sum()
        pump=WaterPump(6.,.98)
        pump.differential_pressure_setpoint=pressure
        return pump.compute_pump_power(flow)
    expected=real_power(combined)-real_power(others)
    assert p._marginal_pump_power(group,plan,260.,332.)==pytest.approx(expected)
    assert expected>0.
    np.testing.assert_array_equal(p.applied[-1][2],before)
    np.testing.assert_array_equal(p.applied[-1][1],supply)


def test_impossible_coast_is_rejected_before_extra_planner_queries(monkeypatch):
    p,args,_=_toy()
    args[4]=np.full(3,-20000.)
    calls=[]
    def fixed(*call_args):
        calls.append(1)
        return {'run':1,'pressure':200.,'damper':np.full(3,.1),
                'recirc':.7,'conductance':np.full(3,100.),'supply':np.full(3,290.),
                'coil':np.full(3,25000.),'miss':0.}
    monkeypatch.setattr(Team3HeatBalancePolicy,'_dispatch',fixed)
    p._dispatch(*args)
    assert len(calls)==1
    assert p.pulse_pruned_plans==1
    assert p.pulse_selected_plans==0


def test_backward_interval_endpoints_match_forward_mass_and_air_prediction():
    p,args,_=_toy()
    group,_,low,high,load,mass=args[:6]
    a,b=p._coast_interval(group,low,high,mass,load)
    assert np.all(a<=b)
    reserve=p.MARGIN_SIGMA*p.noise[group]
    for first in (a,b):
        second=p._coast_after_first(group,first,mass,load)
        assert np.all(second>=low+reserve-1e-10)
        assert np.all(second<=high-reserve+1e-10)
    assert np.any(a>low)
    assert np.any(a<low+1.)
