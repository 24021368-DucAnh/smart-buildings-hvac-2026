"""Analytic and independent LP checks; synthetic data, no simulator."""

import importlib
import importlib.util
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.optimize import linprog


@pytest.fixture(scope="module")
def planner():
    if importlib.util.find_spec("team_tools.hvac_constrained_dispatch") is None:
        return None
    return importlib.import_module("team_tools.hvac_constrained_dispatch")


def evaluate(plan, args, water_price=.065, fan_price=.16):
    zone, forecast, gain, low, high, design, outside, water = map(np.asarray, args)
    predicted = forecast + gain * plan.delivered_kw
    violation = np.maximum(low-predicted, 0).sum()+np.maximum(predicted-high, 0).sum()
    if not plan.run:
        assert not np.any(plan.delivered_kw) and not np.any(plan.reheat_kw)
        return violation, 0.
    pressure, setting = plan.pressure_pa, plan.supply_setpoint_k
    assert pressure in [200.,400.,800.,1400.,2000.] and setting in [285.,289.,293.,298.,305.]
    mixed=.7*zone.mean()+.3*outside;supply=min(mixed,setting)
    flow=design*np.sqrt(pressure/2000.)*plan.damper
    assert np.all(plan.damper>=.1-1e-10) and np.all(plan.damper<=1+1e-10)
    assert np.all(plan.reheat_kw>=-1e-10)
    coil=.56*max(water-supply,0)
    assert np.all(plan.reheat_kw<=coil+1e-9)
    assert np.all(plan.reheat_kw<=1.206*flow*max(308.15-supply,0)+1e-9)
    assert np.allclose(plan.delivered_kw,1.206*flow*(supply-zone)+plan.reheat_kw,atol=1e-10)
    if coil>0:assert np.allclose(plan.reheat,plan.reheat_kw/coil)
    else:assert not np.any(plan.reheat)
    electric=flow.sum()*((1.3/900.)*pressure+(1.206/3.5)*(mixed-supply))
    assert plan.estimated_plant_kw==pytest.approx(electric+plan.reheat_kw.sum(),abs=1e-9)
    return violation,fan_price*electric+water_price*plan.reheat_kw.sum()


def oracle(args, water_price=.065, fan_price=.16):
    zone,t,gain,low,high,design,outside,water=map(np.asarray,args)
    mixed=.7*zone.mean()+.3*outside
    incumbent=(np.maximum(low-t,0).sum()+np.maximum(t-high,0).sum(),0.)
    for setting in [285.,289.,293.,298.,305.]:
        supply=min(mixed,setting)
        for pressure in [200.,400.,800.,1400.,2000.]:
            total_violation=total_energy=0.
            for z,p,g,l,u,d in zip(zone,t,gain,low,high,design,strict=True):
                max_flow=d*np.sqrt(pressure/2000.)
                a=1.206*(supply-z);discharge=1.206*max(308.15-supply,0)
                electrical=(1.3/900.)*pressure+(1.206/3.5)*(mixed-supply)
                matrix=np.array([[-discharge,1,0,0],[-g*a,-g,-1,0],[g*a,g,0,-1]])
                bound=np.array([0,p-l,u-p])
                limits=[(.1*max_flow,max_flow),(0,.56*max(water-supply,0)),(0,None),(0,None)]
                first=linprog([0,0,1,1],A_ub=matrix,b_ub=bound,bounds=limits,method="highs")
                assert first.success
                second=linprog([fan_price*electrical,water_price,0,0],
                    A_ub=np.vstack([matrix,[0,0,1,1]]),b_ub=np.r_[bound,max(0,first.fun)+1e-10],
                    bounds=limits,method="highs")
                assert second.success
                total_violation+=first.fun;total_energy+=second.fun
            if total_violation<incumbent[0]-1e-8 or (abs(total_violation-incumbent[0])<=1e-8 and total_energy<incumbent[1]-1e-8):
                incumbent=(total_violation,total_energy)
    return incumbent


def test_feasible_comfort_is_enforced_despite_large_energy_penalty(planner):
    assert planner is not None, "Constrained planner is not implemented"
    args=([295.],[293.],[1.],[294.],[296.],[2.],295.,335.)
    plan=planner.constrained_plan_ahu(*args,water_price=100.)
    violation,cost=evaluate(plan,args,water_price=100.)
    assert plan.run and violation<1e-9
    assert plan.delivered_kw[0]==pytest.approx(1.,abs=1e-8)
    assert plan.reheat_kw[0]==pytest.approx(1.,abs=1e-8)
    assert plan.damper[0]==pytest.approx(.1,abs=1e-8)


@pytest.mark.parametrize("args",[
    ([295.],[293.],[1.],[294.],[296.],[2.],295.,335.),
    ([295.,297.],[292.,300.],[.16,.8],[294.,294.],[297.,297.],[2.,1.],305.,335.),
    ([290.,303.],[278.,310.],[.2,.5],[294.,294.],[297.,297.],[.2,.4],230.,280.),
    ([300.],[310.],[.16],[294.],[297.],[.1],330.,275.),
    ([310.],[312.],[.7],[294.],[297.],[2.],330.,360.),
    ([290.],[275.],[.4],[294.],[297.],[.1],230.,360.),
])
def test_matches_independent_lexicographic_lp_oracle(planner,args):
    actual=evaluate(planner.constrained_plan_ahu(*args),args)
    expected=oracle(args)
    assert actual[0]==pytest.approx(expected[0],abs=2e-8)
    assert actual[1]==pytest.approx(expected[1],abs=2e-7)


def test_off_forecast_can_beat_every_on_choice_and_wins_ties(planner):
    args=([295.],[295.],[.4],[294.],[297.],[2.],305.,335.)
    p=planner.constrained_plan_ahu(*args)
    assert not p.run and evaluate(p,args)==(0.,0.)
    assert not planner.constrained_plan_ahu(*args,water_price=0.,fan_price=0.).run


def test_room_permutation_preserves_physical_allocation(planner):
    args=([295.,297.,292.],[292.,300.,291.],[.16,.8,.4],[294.]*3,[297.]*3,[2.,1.,1.5],305.,335.)
    order=np.array([2,0,1]);permuted=[np.asarray(x)[order] for x in args[:6]]+list(args[6:])
    a=planner.constrained_plan_ahu(*args);b=planner.constrained_plan_ahu(*permuted)
    assert (a.run,a.pressure_pa,a.supply_setpoint_k)==(b.run,b.pressure_pa,b.supply_setpoint_k)
    for name in ['damper','reheat','delivered_kw','reheat_kw']:
        np.testing.assert_allclose(getattr(a,name)[order],getattr(b,name),atol=1e-10)


def test_cold_projection_matches_b_priors_thresholds_without_mutation(planner):
    from team_tools.hvac_zone_response import ZoneResponse
    model=ZoneResponse(3);model.coefficients[:]=[[.08,.7],[.02,.4],[.04,.6]]
    model.accepted[:]=[11,12,12];model.control_samples[:]=[12,11,12]
    before=model.coefficients.copy();t=np.array([290.,295.,300.]);outside=250.
    projected,gain=planner.cold_projection(model,t,outside)
    np.testing.assert_allclose(projected,[288.2,292.3,294.])
    np.testing.assert_allclose(gain,[2.1,.75,1.8])
    low=np.array([294.]*3);high=np.array([297.]*3)
    np.testing.assert_allclose((np.clip(projected,low,high)-projected)/gain,
                               model.demand(t,outside,low,high))
    np.testing.assert_array_equal(model.coefficients,before)
    assert model.previous is None


@pytest.mark.parametrize('field,value',[(0,[]),(1,[float('nan')]),(2,[0.]),(2,[-.1]),(3,[298.]),(5,[0.])])
def test_malformed_inputs_rejected(planner,field,value):
    args=[[295.],[293.],[.3],[294.],[297.],[2.],295.,335.];args[field]=value
    with pytest.raises(ValueError):planner.constrained_plan_ahu(*args)


@pytest.mark.parametrize('options',[dict(water_price=-1.),dict(fan_price=float('nan')),dict(comfort_weight=0.)])
def test_invalid_energy_or_priority_weights_rejected(planner,options):
    with pytest.raises(ValueError):
        planner.constrained_plan_ahu([295.],[293.],[.3],[294.],[297.],[2.],295.,335.,**options)
