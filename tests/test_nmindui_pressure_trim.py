"""Contract checks for R04 and the public simulator's airflow and fan equations."""
import numpy as np
import pytest

from smart_buildings.smart_control.simulator.air_handler import AirHandler
from smart_buildings.smart_control.simulator.vav import Vav
from smart_buildings.smart_control.utils.bounded_action_normalizer import (
    BoundedActionNormalizer,
)
from team.research.nmindui_20261209 import pressure_trim as r04
from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy


DAMPER = "supply_air_damper_percentage_command"
VALVE = "reheat_valve_percentage_command"
PRESSURE = "supply_air_static_pressure_setpoint"


def _air_and_fan(pressure, dampers, rated_flows, recirculation=0.7):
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
    return np.asarray(flows), (
        ahu.compute_intake_fan_energy_rate() + ahu.compute_exhaust_fan_energy_rate()
    )


def test_floor_binding_trim_preserves_each_zone_and_reduces_fan_watts():
    dampers = np.array([0.2, 0.5])
    pressure, result = r04.trim_pressure(800.0, dampers)
    assert pressure == 200.0
    np.testing.assert_allclose(result, [0.4, 1.0])
    np.testing.assert_array_equal(dampers, [0.2, 0.5])
    assert not np.shares_memory(result, dampers)

    old_flows, old_watts = _air_and_fan(800.0, dampers, [2.0, 1.0])
    new_flows, new_watts = _air_and_fan(pressure, result, [2.0, 1.0])
    # Rated flow at 2000 Pa, calculated independently in m³/s.
    np.testing.assert_allclose(old_flows, [0.2529822128, 0.3162277660])
    np.testing.assert_allclose(new_flows, old_flows, rtol=1e-12)
    assert 0.0 < new_watts < old_watts
    assert new_watts == pytest.approx(old_watts / 4.0)


def test_trim_stops_at_the_pressure_needed_by_the_largest_damper():
    pressure, dampers = r04.trim_pressure(800.0, np.array([0.1, 0.75, 0.3]))
    assert pressure == 450.0
    np.testing.assert_allclose(dampers, [2.0 / 15.0, 1.0, 0.4])


@pytest.mark.parametrize(
    "pressure,dampers",
    [(0.0, [0.2, 0.5]), (200.0, [0.2, 0.5]), (800.0, [0.2, 1.0])],
)
def test_trim_no_op_still_returns_an_independent_array(pressure, dampers):
    original = np.array(dampers)
    result_pressure, result = r04.trim_pressure(pressure, original)
    assert result_pressure == pressure
    np.testing.assert_array_equal(result, original)
    assert not np.shares_memory(result, original)


@pytest.mark.parametrize(
    "pressure,floor,dampers",
    [
        (np.nan, 200.0, [0.2]),
        (np.inf, 200.0, [0.2]),
        (-1.0, 200.0, [0.2]),
        (800.0, np.nan, [0.2]),
        (800.0, np.inf, [0.2]),
        (800.0, 0.0, [0.2]),
        (800.0, -1.0, [0.2]),
        (800.0, 200.0, [np.nan]),
        (800.0, 200.0, [np.inf]),
        (800.0, 200.0, [-0.1, 0.2]),
        (800.0, 200.0, [0.2, 1.1]),
        (800.0, 200.0, []),
        (800.0, 200.0, [[0.2]]),
    ],
)
def test_trim_rejects_nonphysical_inputs(pressure, floor, dampers):
    with pytest.raises(ValueError):
        r04.trim_pressure(pressure, np.array(dampers), floor_pa=floor)


def _layout(groups, *, different_normalizers=False):
    zone_count = sum(map(len, groups))
    ahu_count = len(groups)
    zone_names = [f"VAV_{i}" for i in range(1, zone_count + 1)]
    ahu_names = [f"ahu_{i}" for i in range(1, ahu_count + 1)]
    water_slot = 3 * ahu_count
    pressure_slot = water_slot + 1
    vav_offset = pressure_slot + 1
    normalizers = {
        DAMPER: BoundedActionNormalizer(0.0, 1.0, -0.8, 0.9)
        if different_normalizers
        else BoundedActionNormalizer(0.0, 1.0),
        **{
            f"{ahu}_{PRESSURE}": BoundedActionNormalizer(
                0.0, 2400.0 + 100.0 * i, -0.9, 0.9
            ) if different_normalizers else BoundedActionNormalizer(0.0, 2000.0)
            for i, ahu in enumerate(ahu_names)
        },
    }
    meta = {
        "n_continuous_action": vav_offset + 2 * zone_count,
        "n_discrete_action": ahu_count + 1,
        "observation_field_names": (
            [f"{zone}_zone_air_temperature_sensor" for zone in zone_names]
            + [f"ahs_{ahu}_outside_air_temperature_sensor" for ahu in ahu_names]
            + ["hws_supply_water_temperature_sensor", "comfort_mode_now", "num_occupants"]
            + [f"{zone}_supply_air_flowrate_setpoint" for zone in zone_names]
        ),
        "zone_action_indices": {
            zone: {DAMPER: vav_offset + 2 * i, VALVE: vav_offset + 2 * i + 1}
            for i, zone in enumerate(zone_names)
        },
        "ahu_zone_assignments": {
            ahu: [f"room_{i}" for i in group]
            for ahu, group in zip(ahu_names, groups, strict=True)
        },
        "temp_indices": list(range(0, 3 * ahu_count, 3)),
        "pressure_indices": [*range(1, 3 * ahu_count, 3), pressure_slot],
        "recirculation_indices": list(range(2, 3 * ahu_count, 3)),
        "water_indices": [water_slot],
        "comfort_temp_window": [293.15, 297.15],
        "morning_start_hour": 6,
        "evening_start_hour": 19,
        "action_normalization_metadata": {
            name: {
                "min_native_value": normalizer.min_native_value,
                "max_native_value": normalizer.max_native_value,
                "min_normalized_value": normalizer.min_normalized_value,
                "max_normalized_value": normalizer.max_normalized_value,
            }
            for name, normalizer in normalizers.items()
        },
    }
    rated_flows = np.linspace(1.7, 2.3, zone_count, dtype=np.float32)
    temperatures = [291.0, *([295.0] * (zone_count - 1))]
    if ahu_count > 1:
        temperatures[groups[1][0] - 1] = 291.5
    obs = np.array(
        temperatures + [260.0] * ahu_count + [332.0, 1.0, zone_count]
        + rated_flows.tolist(),
        dtype=np.float32,
    )
    return meta, obs, normalizers


def _dispatch_args(*, zone_temperature=291.0, rated_flow=1.7, engaged=True):
    return (
        np.arange(3), np.array([zone_temperature, 294.0, 295.0]),
        np.full(3, 293.3), np.full(3, 297.0), np.zeros(3),
        np.array([291.0, 294.0, 298.0]), 260.0, 332.0,
        np.array([rated_flow, 2.3, 3.1]), engaged,
    )


def test_r04_changes_only_pressure_and_dampers_in_selected_plan():
    meta, _, _ = _layout([[1, 2, 3]])
    baseline = Team3HeatBalancePolicy(meta)
    candidate = r04.Team3FlowPreservingPressurePolicy(meta)
    for policy in (baseline, candidate):
        policy.grid_p.fill(800.0)
    args = _dispatch_args()
    old = baseline._dispatch(*args)
    new = candidate._dispatch(*args)
    assert old["run"] == new["run"] == 1
    assert old["pressure"] == 800.0
    assert new["pressure"] == 200.0
    np.testing.assert_allclose(old["damper"][1:], [0.1, 0.1])
    assert np.all(new["damper"] > old["damper"])
    assert old["coil"][0] > 0.0
    assert new.keys() == old.keys()
    for key in new.keys() - {"pressure", "damper"}:
        np.testing.assert_array_equal(new[key], old[key])

    temperatures, rated_flows = args[1], args[8]
    old_flows, old_watts = _air_and_fan(
        old["pressure"], old["damper"], rated_flows, old["recirc"]
    )
    new_flows, new_watts = _air_and_fan(
        new["pressure"], new["damper"], rated_flows, new["recirc"]
    )
    np.testing.assert_allclose(new_flows, old_flows, rtol=1e-12)
    assert np.average(temperatures, weights=new_flows) == pytest.approx(
        np.average(temperatures, weights=old_flows)
    )

    diagnostics = candidate.experiment_diagnostics()
    assert diagnostics["on_plans"] == diagnostics["eligible_plans"] == 1
    assert diagnostics["trimmed_plans"] == 1
    assert diagnostics["modeled_fan_Wh_before"] == pytest.approx(old_watts / 12.0)
    assert diagnostics["modeled_fan_Wh_after"] == pytest.approx(new_watts / 12.0)
    assert 0.0 <= diagnostics["max_flow_relative_error"] <= 2e-6


@pytest.mark.parametrize(
    "grid_pressure,zone_temperature,rated_flow,engaged,run,full_open",
    [
        (800.0, 291.0, 1.7, False, 0, False),
        (200.0, 291.0, 1.7, True, 1, False),
        (800.0, 277.0, 0.5, True, 1, True),
    ],
    ids=["off", "floor", "full-open"],
)
def test_r04_leaves_ineligible_plans_intact(
    grid_pressure, zone_temperature, rated_flow, engaged, run, full_open
):
    meta, _, _ = _layout([[1, 2, 3]])
    baseline = Team3HeatBalancePolicy(meta)
    candidate = r04.Team3FlowPreservingPressurePolicy(meta)
    for policy in (baseline, candidate):
        policy.grid_p.fill(grid_pressure)
    args = _dispatch_args(
        zone_temperature=zone_temperature, rated_flow=rated_flow, engaged=engaged
    )
    old, new = baseline._dispatch(*args), candidate._dispatch(*args)
    assert old["run"] == run
    assert (np.max(old["damper"]) == 1.0) == full_open
    for key in old:
        np.testing.assert_array_equal(new[key], old[key])

    diagnostics = candidate.experiment_diagnostics()
    assert diagnostics["on_plans"] == run
    assert diagnostics["eligible_plans"] == diagnostics["trimmed_plans"] == 0
    assert diagnostics["modeled_fan_Wh_before"] == diagnostics["modeled_fan_Wh_after"]
    assert (diagnostics["modeled_fan_Wh_before"] > 0.0) == bool(run)


def _assert_same_action(actual, expected):
    for key in expected:
        np.testing.assert_array_equal(actual[key], expected[key])


@pytest.mark.parametrize(
    "groups,different_normalizers",
    [([[1, 2, 3]], False), ([[1, 3, 4], [2, 5]], True)],
    ids=["single-ahu", "interleaved-multiple-ahus"],
)
def test_encoded_float32_actions_preserve_physical_flow_per_ahu(
    groups, different_normalizers
):
    meta, obs, normalizers = _layout(groups, different_normalizers=different_normalizers)
    baseline = Team3HeatBalancePolicy(meta)
    candidate = r04.Team3FlowPreservingPressurePolicy(meta)
    for policy in (baseline, candidate):
        policy.grid_p.fill(800.0)
    original_obs_bytes = obs.tobytes()
    old, new = baseline.get_action(obs), candidate.get_action(obs)
    assert obs.tobytes() == original_obs_bytes
    assert new["continuous_action"].dtype == np.float32
    assert new["discrete_action"].dtype == np.int32
    assert new["continuous_action"].shape == (meta["n_continuous_action"],)
    assert new["discrete_action"].shape == (meta["n_discrete_action"],)
    assert np.all(np.abs(new["continuous_action"]) <= 1.0)
    np.testing.assert_array_equal(new["discrete_action"], np.ones(len(groups) + 1))
    np.testing.assert_array_equal(new["discrete_action"], old["discrete_action"])

    old_c, new_c = old["continuous_action"], new["continuous_action"]
    changed = set(np.flatnonzero(old_c != new_c))
    all_allowed = set()
    for ahu_idx, group in enumerate(groups):
        pressure_slot = meta["pressure_indices"][ahu_idx]
        dampers = [meta["zone_action_indices"][f"VAV_{i}"][DAMPER] for i in group]
        all_allowed.update([pressure_slot, *dampers])
        assert pressure_slot in changed
        assert set(dampers) <= changed
        pressures = [
            normalizers[f"ahu_{ahu_idx + 1}_{PRESSURE}"].setpoint_value(a[pressure_slot])
            for a in (old_c, new_c)
        ]
        native_dampers = [
            [normalizers[DAMPER].setpoint_value(a[slot]) for slot in dampers]
            for a in (old_c, new_c)
        ]
        rated_flows = [obs[-sum(map(len, groups)) + i - 1] for i in group]
        old_flow, old_watts = _air_and_fan(pressures[0], native_dampers[0], rated_flows)
        new_flow, new_watts = _air_and_fan(pressures[1], native_dampers[1], rated_flows)
        assert pressures[0] == pytest.approx(800.0, abs=1e-4)
        assert pressures[1] < pressures[0]
        np.testing.assert_allclose(new_flow, old_flow, rtol=2e-6, atol=1e-8)
        assert new_watts < old_watts

    assert changed == all_allowed
    assert old_c[meta["pressure_indices"][-1]] > -1.0  # The pump is active.
    assert candidate.experiment_diagnostics()["trimmed_plans"] == len(groups)
    for new_value, old_value in zip(candidate.applied[-1], baseline.applied[-1], strict=True):
        np.testing.assert_array_equal(new_value, old_value)


def test_disabled_r04_matches_r01_through_replay_and_fallback():
    meta, obs, _ = _layout([[1, 3, 4], [2, 5]], different_normalizers=True)
    baseline = Team3HeatBalancePolicy(meta)
    disabled = r04.Team3FlowPreservingPressurePolicy(meta, pressure_trim_enabled=False)
    for policy in (baseline, disabled):
        policy.grid_p.fill(800.0)
    for step in range(16):
        reading = obs.copy()
        reading[0] += np.float32(step * 0.03)
        _assert_same_action(disabled.get_action(reading), baseline.get_action(reading))
    bad = np.array([], dtype=np.float32)
    _assert_same_action(disabled.get_action(bad), baseline.get_action(bad))
    diagnostics = disabled.experiment_diagnostics()
    assert diagnostics["trimmed_plans"] == 0
    assert diagnostics["modeled_fan_Wh_before"] == diagnostics["modeled_fan_Wh_after"]
    assert diagnostics["occupancy_guarded_steps"] == 1


def test_enabled_r04_resets_diagnostics_and_matches_fresh_after_bad_observation():
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = r04.Team3FlowPreservingPressurePolicy(meta)
    policy.grid_p.fill(800.0)
    expected = policy.get_action(obs)
    assert policy.experiment_diagnostics()["trimmed_plans"] == 1

    bad = np.array([], dtype=np.float32)
    _assert_same_action(policy.get_action(bad), expected)
    assert policy.experiment_diagnostics()["occupancy_guarded_steps"] == 1
    assert policy.experiment_diagnostics()["trimmed_plans"] == 1
    policy.reset()
    fresh = r04.Team3FlowPreservingPressurePolicy(meta)
    fresh.grid_p.fill(800.0)
    assert policy.experiment_diagnostics() == fresh.experiment_diagnostics()
    for key in (
        "on_plans", "eligible_plans", "trimmed_plans", "modeled_fan_Wh_before",
        "modeled_fan_Wh_after", "max_flow_relative_error",
    ):
        assert policy.experiment_diagnostics()[key] == 0
    _assert_same_action(policy.get_action(bad), fresh.get_action(bad))
    for _ in range(8):
        _assert_same_action(policy.get_action(obs), fresh.get_action(obs))
    assert policy.experiment_diagnostics() == fresh.experiment_diagnostics()
