"""R11 physical power units, bounded optimization and source embedding."""

import json

import numpy as np
import pytest

from team.research.nmindui_20261209.economic_water import (
    COIL_WK, PUMP_EFFICIENCY, TANK_UA_W_PER_K, WATER_VOLUMETRIC_CAPACITY,
    Team3EconomicWaterPolicy, economic_water_target, pump_power_at_temperature,
)
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout


def test_power_matches_official_pump_and_boiler_slope():
    from smart_buildings.smart_control.simulator.pump import WaterPump
    from smart_buildings.smart_control.simulator.boiler import Boiler
    q, supply, temperature = np.array([5000., 9000.]), np.array([288., 291.]), 340.
    pressure = 1.03 * np.max(q/(COIL_WK*(temperature-supply)))**2
    volume = np.sum(q/(WATER_VOLUMETRIC_CAPACITY*(temperature-supply)))
    pump = WaterPump(6., PUMP_EFFICIENCY)
    pump.differential_pressure_setpoint = pressure
    assert pump.compute_pump_power(volume) == pytest.approx(pump_power_at_temperature(temperature,q,supply))
    boiler = Boiler(332.)
    assert boiler.compute_thermal_dissipation_rate(340.,290.)/50. == pytest.approx(TANK_UA_W_PER_K)


@pytest.mark.parametrize("q", ([100.,300.,500.], [5000.,12000.,16000.], [1000.,8000.,3000.]))
def test_optimizer_matches_dense_feasible_search(q):
    q, supply = np.array(q), np.array([287.,290.,293.])
    target = economic_water_target(q,supply,332.,350.,1.9)
    feasible = max(332., np.max(supply+q*np.sqrt(1.03)/(COIL_WK*np.sqrt(20.))))
    grid = np.linspace(feasible,350.,10001)
    def cost(t):
        return 1.9*pump_power_at_temperature(t,q,supply)+TANK_UA_W_PER_K*(t-332.)
    assert 332. <= target <= 350.
    assert cost(target) <= min(map(cost,grid))+1e-5
    assert 1.03*np.max(q/(COIL_WK*(target-supply)))**2 <= 20.+1e-8


def test_invalid_objective_inputs_fail_explicitly():
    with pytest.raises(ValueError):
        economic_water_target([np.nan],[290.],332.,350.,1.9)
    with pytest.raises(ValueError):
        economic_water_target([1.],[340.],332.,350.,1.9)


def test_flag_off_preserves_r04_actions_and_reset():
    meta,obs,_ = _layout([[1,2,3],[4,5]])
    base = Team3FlowPreservingPressurePolicy(meta)
    candidate = Team3EconomicWaterPolicy(meta,economic_water_enabled=False)
    for _ in range(2):
        base.reset()
        candidate.reset()
        for _ in range(8):
            a,b = base.get_action(obs),candidate.get_action(obs)
            for key in a:
                np.testing.assert_array_equal(a[key],b[key])
            np.testing.assert_array_equal(base.gain,candidate.gain)
        assert candidate.economic_water_changed_steps == 0


def test_active_target_is_only_raised_and_idle_timeout_resets(monkeypatch):
    meta,obs,_ = _layout([[1,2,3]])
    base,candidate = Team3FlowPreservingPressurePolicy(meta),Team3EconomicWaterPolicy(meta)
    a,b = base.get_action(obs),candidate.get_action(obs)
    slot=candidate.water_slot[0]
    assert b['continuous_action'][slot] >= a['continuous_action'][slot]
    assert candidate.stats.get('guarded_steps',0)==0
    candidate.economic_water_target_K=350.
    candidate.heat_clock=24
    def idle(self,obs):
        return {'continuous_action':np.zeros(self.n_continuous,dtype=np.float32),
                'discrete_action':np.zeros(self.n_discrete,dtype=np.int32)}
    monkeypatch.setattr(Team3FlowPreservingPressurePolicy,'_decide',idle)
    candidate._decide(obs)
    assert candidate.economic_water_target_K==310.
    candidate.reset()
    assert candidate.last_action is None
    assert candidate.economic_water_target_K==332.


def test_embedded_policy_matches_local(tmp_path):
    manifest=builder.build(tmp_path/'package',policy='r11')
    notebook=json.loads((tmp_path/'package'/manifest['notebook']).read_bytes())
    scope={}
    for cell in notebook['cells']:
        if cell['cell_type']=='code' and cell['id'] not in ('bootstrap','official-server'):
            exec(compile(''.join(cell['source']),cell['id'],'exec'),scope)
    meta,obs,_=_layout([[1,2,3]])
    local,embedded=Team3EconomicWaterPolicy(meta),scope['Team3EconomicWaterPolicy'](meta)
    obs[local.temp_col] = 289.
    for _ in range(12):
        a,b=local.get_action(obs),embedded.get_action(obs)
        for key in a:
            np.testing.assert_array_equal(a[key],b[key])
    assert local.economic_water_changed_steps>0
    assert local.stats.get('guarded_steps',0)==0
