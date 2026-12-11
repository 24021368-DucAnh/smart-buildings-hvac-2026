"""Physical behavior checks; no building rollout or fabricated control score."""
import math

import numpy as np
import pytest

from team_tools import plant_microbench as m
from smart_buildings.smart_control.simulator import pump, smart_device


def test_fixed_heat_hotter_water_preserves_delivery_and_reduces_pump():
    cold=m.loop_state([16000.]*8,[294.]*8,332.)
    hot=m.loop_state([16000.]*8,[294.]*8,350.)
    assert cold['feasible'] and hot['feasible']
    assert cold['pressure_bar']==pytest.approx(11.612211139113594)
    assert hot['pressure_bar']==pytest.approx(5.346949261760212)
    assert hot['pump_w']<cold['pump_w']
    np.testing.assert_allclose(hot['delivered_w'],[16000.]*8,rtol=1e-12)
    p=pump.WaterPump(1.,.98,device_id='unit')
    p.differential_pressure_setpoint=hot['pressure_bar']
    p.run_command=smart_device.RunStatus.ON
    assert hot['pump_w']==pytest.approx(p.compute_pump_power(hot['flow_m3_s']))


def test_capacity_shortfall_is_not_reported_as_feasible_energy_saving():
    row=m.loop_state([50000.],[294.],310.)
    assert not row['feasible'] and row['deficit_w']>0
    assert row['pressure_bar']==20.
    assert row['delivered_w'][0]<50000.
    run=m.rollout([(np.array([50000.]),np.array([294.]))]*4,'constant332')
    assert not run['comparable'] and run['deficit_j']>0


@pytest.mark.parametrize('q,s,water',[
    ([],[],332.),([-1.],[294.],332.),([1.],[float('nan')],332.),
    ([1.,2.],[294.],332.),([1.],[294.],float('inf')),
])
def test_invalid_physical_inputs_rejected(q,s,water):
    with pytest.raises(ValueError):m.loop_state(q,s,water)


def test_idle_frontier_has_no_pump_and_lowest_target_has_lowest_standing_loss():
    rows=m.frontier([0.],[294.],270.,1.9)
    assert len(rows)==41 and all(r['pump_w']==0 for r in rows)
    assert min(rows,key=lambda r:r['equivalent_w'])['water_k']==310.


def test_frontier_excludes_hydraulically_infeasible_temperatures():
    rows=m.frontier([16000.],[294.],270.,1.9)
    assert rows and min(r['water_k'] for r in rows)>310.
    assert all(r['feasible'] for r in rows)


@pytest.mark.parametrize('strategy',['threshold04','constant332','constant350','steady_frontier'])
def test_tank_energy_conservation_and_common_terminal_state(strategy):
    profile=[(np.array([8000.]*4),np.array([294.]*4)) for _ in range(24)]
    result=m.rollout(profile,strategy)
    assert result['comparable']
    assert result['final_water_k']==pytest.approx(350.,abs=1e-8)
    assert result['requested_heat_j']==pytest.approx(result['delivered_heat_j'],rel=1e-12)
    assert abs(result['energy_residual_j'])<1e-6*result['gas_j']
    assert result['gas_j']-result['storage_change_j']==pytest.approx(
        result['delivered_heat_j']+result['standing_loss_j'],rel=1e-12)


def test_common_terminal_recharge_exposes_initial_heat_storage_cost():
    profile=[(np.zeros(1),np.array([294.])) for _ in range(12)]
    run=m.rollout(profile,'constant332')
    assert run['storage_change_j']>100_000_000.
    assert run['gas_j']>run['standing_loss_j']
    assert run['gas_j']-run['storage_change_j']==pytest.approx(run['standing_loss_j'],abs=1e-5)


@pytest.mark.parametrize('ratio',[0.,-1.,float('nan')])
def test_bad_fuel_weight_rejected(ratio):
    with pytest.raises(ValueError):m.frontier([1000.],[294.],270.,ratio)


def test_unknown_strategy_rejected():
    with pytest.raises(ValueError):m.rollout([(np.ones(1),np.array([294.]))],'invented')


def test_initial_idle_matches_frozen_reset_no_recent_heating():
    # Frozen controller starts heat_clock=10**6: no24step carryover at reset.
    profile=[(np.zeros(1),np.array([294.])) for _ in range(288)]
    actual=m.rollout(profile,'threshold04')
    # Independent official-component reference: immediate310, common350tail.
    from smart_buildings.smart_control.simulator import boiler
    tank=boiler.Boiler(332.,heating_rate=.5,device_id='idle_reference')
    gas_j=0.
    for k in range(304):
        tank.supply_water_temperature_setpoint=310. if k<288 else 350.
        tank.apply_heat_draw(0.,270.,300.)
        gas_j+=tank.compute_thermal_energy_rate(0.,270.,0.)*300.
    assert actual['gas_j']==pytest.approx(gas_j,abs=1e-7)
