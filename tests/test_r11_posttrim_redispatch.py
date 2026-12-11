from unittest.mock import patch
import numpy as np
import pytest
from team.research.nmindui_20261209.airflow_redispatch import Team3PostTrimRedispatchPolicy as R11,plan_metrics
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy as R04
from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy
from smart_buildings.smart_control.simulator.air_handler import AirHandler
from test_nmindui_pressure_trim import _layout,_assert_same_action

def fixture(cls=R11):
    meta,_,_=_layout([list(range(1,40))]);p=cls(meta)
    t=np.full(39,294.1);t[0]=280.;lo=np.full(39,294.1);hi=np.full(39,296.9)
    args=(np.arange(39),t,lo,hi,np.zeros(39),t.copy(),260.,332.,np.full(39,2.),True)
    return p,args

def test_trimmed_heating_plan_can_reduce_forced_air_and_requested_heat():
    b,args=fixture(R04);p,_=fixture();baseline=b._dispatch(*args);candidate=p._dispatch(*args)
    bm,cm=plan_metrics(p,baseline,args),plan_metrics(p,candidate,args)
    assert baseline['pressure']==pytest.approx(419.6812299981882)
    assert sum(baseline['coil'])==pytest.approx(72755.35815252496)
    assert sum(candidate['coil'])==pytest.approx(71191.67364340406)
    assert cm['electric_w']==pytest.approx(2665.854223002649)
    assert np.all(candidate['conductance']<=baseline['conductance']+1e-8)
    assert np.all(candidate['coil']<=baseline['coil']+1e-8)
    np.testing.assert_array_equal(candidate['supply'],baseline['supply'])
    assert np.all(cm['miss']<=bm['miss']+1e-8)
    water=args[7]
    pb=1.03*np.max(baseline['coil']/(p.COIL_WK*(water-baseline['supply'])))**2
    pc=1.03*np.max(candidate['coil']/(p.COIL_WK*(water-candidate['supply'])))**2
    assert pc<=pb
    ahu=AirHandler(candidate['recirc'],candidate['setpoint'],candidate['pressure'],.9)
    ahu.air_flow_rate=sum(candidate['conductance'])/p.AIR_WK
    actual=ahu.compute_intake_fan_energy_rate()+ahu.compute_exhaust_fan_energy_rate()+abs(ahu.compute_cooling_electrical_energy_rate(float(np.mean(args[1])),args[6]))
    assert cm['electric_w']==pytest.approx(actual)
    assert p.r11_refined_plans==1

def test_failed_probe_retains_baseline_and_restores_grid_arrays():
    p,args=fixture();b,_=fixture(R04);expected=b._dispatch(*args)
    original=tuple(x.copy() for x in (p.grid_p,p.grid_s,p.grid_r));method=Team3HeatBalancePolicy._dispatch;calls=0
    def fail_second(self,*args):
        nonlocal calls
        calls+=1
        if calls==2:raise ValueError('probe failed')
        return method(self,*args)
    with patch.object(Team3HeatBalancePolicy,'_dispatch',fail_second):actual=p._dispatch(*args)
    np.testing.assert_array_equal(actual['conductance'],expected['conductance'])
    for a,c in zip(original,(p.grid_p,p.grid_s,p.grid_r)):np.testing.assert_array_equal(a,c)
    assert p.r11_errors==1

def test_disabled_is_exact_r04_over_actions_and_reset():
    meta,obs,_=_layout([[1,2],[3]],different_normalizers=True);a,b=R04(meta),R11(meta,redispatch_enabled=False)
    for _ in range(4):_assert_same_action(a.get_action(obs),b.get_action(obs))
    a.reset();b.reset();_assert_same_action(a.get_action(obs),b.get_action(obs))

def test_reset_and_nontrimmed_plan_no_probe():
    p,args=fixture();p._dispatch(*args);p.reset();assert p.r11_refined_plans==p.r11_errors==0
    p,args=fixture();p.grid_p=np.array([p.PRESSURE_FLOOR])
    method=Team3HeatBalancePolicy._dispatch;calls=0
    def counted(self,*values):
        nonlocal calls
        calls+=1
        return method(self,*values)
    with patch.object(Team3HeatBalancePolicy,'_dispatch',counted):actual=p._dispatch(*args)
    assert actual['run']==p.on_plans==1
    assert actual['pressure']==p.PRESSURE_FLOOR
    assert calls==p.r11_dispatches==1
    assert p.trimmed_plans==p.r11_eligible_plans==p.r11_refined_plans==0
    assert p.r11_max_extra_grid_rows==0


def _independent_metrics(policy,plan,args):
    """Check the admission gates with the native AHU and zone heat balance."""
    group,temp,low,high,load,mass,outside,_,_,_=args
    ahu=AirHandler(plan['recirc'],plan['setpoint'],plan['pressure'],.9)
    ahu.air_flow_rate=float(np.sum(plan['conductance'])/policy.AIR_WK)
    electric=(ahu.compute_intake_fan_energy_rate()+ahu.compute_exhaust_fan_energy_rate()
              +abs(ahu.compute_cooling_electrical_energy_rate(float(np.mean(temp)),outside)))
    flow=plan['conductance'];gain=policy.gain[group];tie=policy.coupling[group]
    net_heat=(plan['coil']+flow*(plan['supply']-temp)+load+tie*(mass-temp))
    after=temp+gain*net_heat/(1+gain*(flow+tie))
    miss=np.maximum(low-after,0.)+np.maximum(after-high,0.)
    return electric,float(np.sum(plan['coil'])),miss


@pytest.mark.parametrize('kind',['valid','coil','flow','supply','pressure','miss'])
def test_only_the_violated_guard_rejects_an_otherwise_winning_proposal(kind):
    p,args=fixture();b,_=fixture(R04)
    # This warmer zone has comfort slack, so extra flow need not add a miss.
    args[1][1]=args[5][1]=295.
    base=b._dispatch(*args)
    witness,_=fixture();good=witness._dispatch(*args)
    assert witness.r11_refined_plans==1
    proposal={k:(v.copy() if isinstance(v,np.ndarray) else v) for k,v in good.items()}
    if kind=='coil':proposal['coil'][1]=base['coil'][1]+1.
    elif kind=='flow':proposal['conductance'][1]=base['conductance'][1]+1.
    elif kind=='supply':proposal['supply'][1]+=1.
    elif kind=='pressure':proposal['pressure']=base['pressure']+1.
    elif kind=='miss':proposal['coil'][0]-=100.
    # Keep native damper/flow consistency even when flow or pressure changes.
    proposal['damper']=(proposal['conductance']/p.AIR_WK/args[8]
                        *np.sqrt(p.DESIGN_PRESSURE/proposal['pressure']))
    assert np.all((proposal['damper']>=0.) & (proposal['damper']<=1.+1e-12))

    be,bc,bm=_independent_metrics(p,base,args)
    pe,pc,pm=_independent_metrics(p,proposal,args)
    assert be==pytest.approx(2742.7187632173036)
    assert bc==pytest.approx(71477.27335596507)
    assert pe<be-50. and pc<bc-1400.  # Both strict-improvement gates stay open.
    metrics=plan_metrics(p,proposal,args)
    assert metrics['electric_w']==pytest.approx(pe)
    assert metrics['coil_w']==pytest.approx(pc)
    np.testing.assert_allclose(metrics['miss'],pm,atol=1e-12)
    gates={
        'coil':bool(np.all(proposal['coil']<=base['coil']+1e-8)),
        'flow':bool(np.all(proposal['conductance']<=base['conductance']+1e-8)),
        'supply':np.array_equal(proposal['supply'],base['supply']),
        'pressure':proposal['pressure']<=base['pressure']+1e-8,
        'miss':bool(np.all(pm<=bm+1e-8)),
    }
    assert gates=={guard:guard!=kind for guard in gates}
    assert proposal['run']==base['run']==1
    assert proposal['setpoint']==base['setpoint']
    assert proposal['recirc']==base['recirc']

    method=Team3HeatBalancePolicy._dispatch;calls=0
    def second(self,*values):
        nonlocal calls
        calls+=1
        return proposal if calls==2 else method(self,*values)
    # Isolate admission: normal trimming would erase the pressure violation.
    # R04's baseline still uses its real trim; only R11's probe trim is identity.
    with patch.object(Team3HeatBalancePolicy,'_dispatch',second),patch(
        'team.research.nmindui_20261209.airflow_redispatch.trim_pressure',
        side_effect=lambda pressure,dampers,**_: (pressure,dampers),
    ) as probe_trim:
        actual=p._dispatch(*args)
    assert calls==2 and probe_trim.call_count==1
    assert p.r11_eligible_plans==1 and p.r11_errors==0
    expected=proposal if kind=='valid' else base
    for key in ('coil','conductance','supply','damper'):
        np.testing.assert_array_equal(actual[key],expected[key])
    assert actual['pressure']==expected['pressure']
    assert p.r11_refined_plans==int(kind=='valid')
