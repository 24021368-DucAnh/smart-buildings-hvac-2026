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
    meta,obs,_=_layout([[1,2]]);p=R11(meta)
    p.get_action(obs);assert p.r11_refined_plans==0

@pytest.mark.parametrize('kind',['coil','flow','supply','pressure','miss'])
def test_proposals_violating_a_component_or_zone_miss_guard_keep_baseline(kind):
    p,args=fixture();b,_=fixture(R04);base=b._dispatch(*args)
    bad={k:(v.copy() if isinstance(v,np.ndarray) else v) for k,v in base.items()}
    if kind=='coil':bad['coil'][1]+=1.
    elif kind=='flow':bad['conductance'][1]+=1.
    elif kind=='supply':bad['supply'][1]+=1.
    elif kind=='pressure':bad['pressure']+=1.
    else:bad['coil'][0]-=100.
    method=Team3HeatBalancePolicy._dispatch;calls=0
    def second(self,*values):
        nonlocal calls
        calls+=1
        return bad if calls==2 else method(self,*values)
    with patch.object(Team3HeatBalancePolicy,'_dispatch',second):actual=p._dispatch(*args)
    np.testing.assert_array_equal(actual['coil'],base['coil'])
    np.testing.assert_array_equal(actual['conductance'],base['conductance'])
    assert p.r11_refined_plans==0
