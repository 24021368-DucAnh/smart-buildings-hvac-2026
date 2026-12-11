"""Hydraulic trim: emitted actions against real pump, loop and coil models."""

import numpy as np
import pytest

from smart_buildings.smart_control.simulator.air_handler import AirHandler
from smart_buildings.smart_control.simulator.boiler import Boiler
from smart_buildings.smart_control.simulator.hot_water_system import HotWaterSystem
from smart_buildings.smart_control.simulator.pump import WaterPump
from smart_buildings.smart_control.simulator.vav import Vav
from team.research.nmindui_20261209.hydraulic_trim import Team3HydraulicTrimPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from test_nmindui_integration import fixture


def plant(pressure, valves):
    pump = WaterPump(6.0, 0.98)
    loop = HotWaterSystem(Boiler(332.0, 0.5, 0.1), pump)
    loop.differential_pressure_setpoint = pressure
    ahu = AirHandler(0.7, 285, 200, 0.9)
    boxes = []
    for i, valve in enumerate(valves):
        # Vary Kv and airflow to cover unsaturated and discharge-limited coils.
        box = Vav(0.15 + 0.4 * i, 0.05 + 0.03 * i, None, loop, ahu)
        box.damper_setting = 0.5
        box.reheat_valve_setting = float(valve)
        loop.add_demand(box.reheat_flow_factor)
        boxes.append(box)
    return (np.array([b._reheat_flow_rate() for b in boxes]),
            np.array([b.compute_reheat_energy_rate(285, 332) for b in boxes]),
            pump.compute_pump_power(loop.total_flow_rate))


@pytest.mark.parametrize("nz", [1, 3, 12])
@pytest.mark.parametrize("custom_norm", [False, True])
def test_encoded_actions_preserve_physical_heat_and_reduce_pump_power(nz, custom_norm):
    meta, obs = fixture(nz)
    if custom_norm:
        meta['action_normalization_metadata'] = {
            'differential_pressure_setpoint': dict(min_native_value=0., max_native_value=25.,
                                                 min_normalized_value=-0.7, max_normalized_value=0.8),
            'reheat_valve_percentage_command': dict(min_native_value=0., max_native_value=1.,
                                                  min_normalized_value=-0.8, max_normalized_value=0.9),
        }
    base = Team3FlowPreservingPressurePolicy(meta)
    candidate = Team3HydraulicTrimPolicy(meta)
    allowed = [*candidate.valve_slot, candidate.pressure_slot[-1]]
    untouched = np.setdiff1d(np.arange(candidate.n_continuous), allowed)
    active = 0
    for k in range(40):
        current = obs.copy()
        current[:nz] += (k % 8) * 0.04
        previous = current.copy()
        a, b = base.get_action(current), candidate.get_action(current)
        np.testing.assert_array_equal(current, previous)
        np.testing.assert_array_equal(a['discrete_action'], b['discrete_action'])
        np.testing.assert_array_equal(a['continuous_action'][untouched], b['continuous_action'][untouched])
        for old, new in zip(base.applied[-1], candidate.applied[-1]):
            np.testing.assert_array_equal(old, new)
        native = []
        for action in (a, b):
            c = action['continuous_action']
            p = float(candidate._decode_action('differential_pressure_setpoint', c[allowed[-1]], 0, 20))
            v = candidate._decode_action('reheat_valve_percentage_command', c[candidate.valve_slot], 0, 1)
            native.append(plant(p, v))
        flow0, heat0, watts0 = native[0]
        flow1, heat1, watts1 = native[1]
        np.testing.assert_allclose(flow1, flow0, rtol=2e-6, atol=1e-12)
        np.testing.assert_allclose(heat1, heat0, rtol=2e-6, atol=1e-8)
        assert watts1 <= watts0 + 1e-8
        active += int(watts1 < watts0 - 1e-8)
    assert active > 0
    assert candidate.pump_trim_steps > 0
    assert candidate.stats.get('guarded_steps', 0) == 0
    candidate.reset()
    assert candidate.pump_trim_steps == candidate.pump_hydraulic_Wh_saved == 0


def test_disabled_policy_matches_baseline_and_missing_pump_is_unchanged():
    meta, obs = fixture(3)
    for missing in (False, True):
        if missing:
            meta['pressure_indices'] = [1]
        base = Team3FlowPreservingPressurePolicy(meta)
        candidate = Team3HydraulicTrimPolicy(meta, hydraulic_trim_enabled=missing)
        for _ in range(10):
            a, b = base.get_action(obs), candidate.get_action(obs)
            for key in a:
                np.testing.assert_array_equal(a[key], b[key])
        assert candidate.pump_trim_steps == 0


def test_off_pump_is_unchanged():
    meta, obs = fixture(3)
    obs[:3], obs[3], obs[5], obs[6] = 295., 295., 0., 0.
    base = Team3FlowPreservingPressurePolicy(meta)
    candidate = Team3HydraulicTrimPolicy(meta)
    for key, value in base.get_action(obs).items():
        # Compare one action only; a separate object avoids stepping twice.
        if key == 'continuous_action':
            result = candidate.get_action(obs)
        np.testing.assert_array_equal(value, result[key])
    assert candidate.pump_trim_steps == 0
