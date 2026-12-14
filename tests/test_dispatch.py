"""Tests for core dispatch: R04 pressure trim, R20 margin, R26C recovery MPC, R27 closing."""

from types import SimpleNamespace

import numpy as np
import pytest

from conftest import assert_equal_actions, closing_obs, morning_obs
from smart_buildings.smart_control.simulator import constants
from smart_buildings.smart_control.simulator.air_handler import AirHandler
from smart_buildings.smart_control.simulator.vav import Vav
from team.hvac import AdaptiveDispatchPolicy, trim_pressure


def _simulate_air_and_fan(pressure, dampers, rated_flows, recirculation=0.7):
    ahu = AirHandler(
        recirculation=recirculation,
        supply_air_temperature_setpoint=285,
        fan_static_pressure=pressure,
        fan_efficiency=0.9,
    )
    flows = []
    for damper, rated_flow in zip(dampers, rated_flows, strict=True):
        box = Vav(rated_flow, 0.108, None, None, ahu)
        box.damper_setting = float(damper)
        flows.append(box.unrestricted_flow_rate_demand)
    ahu.air_flow_rate = sum(flows)
    watts = ahu.compute_intake_fan_energy_rate() + ahu.compute_exhaust_fan_energy_rate()
    return np.asarray(flows), watts


def test_trim_pressure_preserves_airflow_and_cuts_fan_power():
    dampers = np.array([0.2, 0.5])
    pressure, result = trim_pressure(800.0, dampers)
    assert pressure == 200.0
    np.testing.assert_allclose(result, [0.4, 1.0])
    assert not np.shares_memory(result, dampers)

    old_flows, old_watts = _simulate_air_and_fan(800.0, dampers, [2.0, 1.0])
    new_flows, new_watts = _simulate_air_and_fan(pressure, result, [2.0, 1.0])
    np.testing.assert_allclose(new_flows, old_flows, rtol=1e-12)
    assert new_watts == pytest.approx(old_watts / 4.0)


def test_trim_pressure_preserves_capped_flow_and_reheat():
    def capped_reheat(pressure, dampers):
        ahu = AirHandler(0.7, 285, pressure, 0.9, max_air_flow_rate=0.3)
        loop = SimpleNamespace(flow_factor_sum=0.108, total_flow_rate=0.0001)
        boxes = [Vav(rated, 0.108, None, loop, ahu) for rated in (2.0, 1.0)]
        boxes[0].reheat_valve_setting = 1.0
        for box, damper in zip(boxes, dampers, strict=True):
            box.damper_setting = float(damper)
        demands = [box.unrestricted_flow_rate_demand for box in boxes]
        for demand in demands:
            ahu.add_demand(demand)
        for box in boxes:
            box.supply_air_flow_ratio = ahu.air_flow_rate / sum(demands)
        return (
            [box.flow_rate_demand for box in boxes],
            [box.compute_reheat_energy_rate(285.0, 340.0) for box in boxes],
        )

    orig = np.array([0.2, 0.5])
    trimmed_p, trimmed_d = trim_pressure(800.0, orig)
    expected_flow = np.array([4.0, 5.0]) * (0.3 / 9.0)
    expected_heat = (
        expected_flow[0] * constants.AIR_DENSITY * constants.AIR_HEAT_CAPACITY * (308.15 - 285.0)
    )
    for p, d in ((800.0, orig), (trimmed_p, trimmed_d)):
        flow, heat = capped_reheat(p, d)
        np.testing.assert_allclose(flow, expected_flow, rtol=1e-12)
        np.testing.assert_allclose(heat, [expected_heat, 0.0], rtol=1e-12)


@pytest.mark.parametrize(
    "pressure,floor,dampers",
    [
        (np.nan, 200.0, [0.2]),
        (-1.0, 200.0, [0.2]),
        (800.0, 0.0, [0.2]),
        (800.0, 200.0, [-0.1, 0.2]),
        (800.0, 200.0, [0.2, 1.1]),
        (800.0, 200.0, []),
    ],
)
def test_trim_pressure_rejects_invalid_inputs(pressure, floor, dampers):
    with pytest.raises(ValueError):
        trim_pressure(pressure, np.array(dampers), floor_pa=floor)


def test_morning_recovery_mpc_defers_warmer_ahu_and_resets_cleanly():
    meta, obs = morning_obs(4.5)
    policy = AdaptiveDispatchPolicy(meta, closing_enabled=False)
    baseline = AdaptiveDispatchPolicy(meta, startup_enabled=False, closing_enabled=False)

    act = policy.get_action(obs)
    base_act = baseline.get_action(obs)
    assert policy.start_steps == 15 and policy.deferred == 1
    assert list(base_act["discrete_action"]) == [1, 1, 1]
    assert list(act["discrete_action"]) == [0, 1, 1]
    assert not policy.stats.get("guarded_steps")

    policy.reset()
    assert not policy.started and policy.deferred == 0 and policy.start_checks == 0
    assert_equal_actions(policy.get_action(obs), act)


@pytest.mark.parametrize("end", [17, 19, 21])
def test_closing_step_turns_off_only_at_final_5min_tick(end):
    meta, before = closing_obs(10, end)
    policy = AdaptiveDispatchPolicy(meta, closing_enabled=True)
    ref = AdaptiveDispatchPolicy(meta, closing_enabled=False)

    assert_equal_actions(policy.get_action(before), ref.get_action(before))
    last = closing_obs(5, end)[1]
    act = policy.get_action(last)
    assert ref.get_action(last)["discrete_action"].any()
    assert not act["discrete_action"].any()
    assert policy.closing_steps == 1 and not policy.stats.get("guarded_steps")


@pytest.mark.parametrize("case", ["gap", "soon", "disabled", "no_end", "bad_clock", "no_soon"])
def test_closing_step_rejects_unverified_boundaries(case):
    meta, before = closing_obs(15 if case == "gap" else 10)
    last = closing_obs(5)[1]
    if case == "soon":
        last[-1] = 1.0
    elif case == "no_end":
        del meta["evening_start_hour"]
    elif case == "bad_clock":
        last[-5:-3] *= 0.25
    elif case == "no_soon":
        meta["observation_field_names"].pop()
        before, last = before[:-1], last[:-1]

    policy = AdaptiveDispatchPolicy(meta, closing_enabled=case != "disabled")
    ref = AdaptiveDispatchPolicy(meta, closing_enabled=False)
    for obs in (before, last):
        assert_equal_actions(policy.get_action(obs), ref.get_action(obs))
    assert policy.closing_steps == 0 and not policy.stats.get("guarded_steps")
