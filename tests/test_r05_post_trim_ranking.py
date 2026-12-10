"""Focused R05 candidate-ranking, thermal-plan, and action-contract tests."""

import numpy as np
import pytest

from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.rank_trim import (
    Team3PostTrimRankingPolicy,
    _running_pressure_after_trim,
)
from test_nmindui_pressure_trim import _air_and_fan, _assert_same_action, _dispatch_args, _layout


def test_candidate_pressures_use_the_largest_damper_and_keep_floor_and_full_open():
    pressures = np.array([800.0, 800.0, 200.0])
    dampers = np.array([[0.2, 0.75], [0.2, 1.0], [0.1, 0.2]])
    actual = _running_pressure_after_trim(pressures, dampers, 200.0)
    np.testing.assert_array_equal(actual, [450.0, 800.0, 200.0])


@pytest.mark.parametrize("off_cost,expected_off_to_on", [(1500.0, 0), (400.0, 1)])
def test_candidate_fan_repricing_can_change_grid_and_off_winners(off_cost, expected_off_to_on):
    meta, _, _ = _layout([[1, 2]])
    policy = Team3PostTrimRankingPolicy(meta)
    # Same actual airflow. At 400 Pa the first row needs a full-open damper.
    # The second row can trim from 800 to 200 Pa. Including the thermal costs
    # below, the first row costs about 627 and the second drops from 1211 to 387.
    best = policy._rank_candidates(
        np.array([400.0, 800.0]),
        np.full(2, 0.7),
        np.array([[1.0, 0.2], [0.2, 0.5]]),
        np.full(2, 0.5 * policy.AIR_WK),
        np.full(2, 20.0),
        np.array([[10.0, 0.0], [15.0, 0.0]]),
        np.array([[0.001, 0.0], [0.002, 0.0]]),
        off_cost,
    )
    assert best == 1
    diagnostics = policy.experiment_diagnostics()
    assert diagnostics["rank_evaluations"] == diagnostics["rank_changed"] == 1
    assert diagnostics["off_to_on"] == expected_off_to_on


def test_actual_dispatch_can_switch_from_off_to_on():
    meta, _, _ = _layout([[1]])
    r04 = Team3FlowPreservingPressurePolicy(meta)
    r05 = Team3PostTrimRankingPolicy(meta)
    for policy in (r04, r05):
        policy.grid_p.fill(800.0)
        policy.grid_s.fill(290.0)
        policy.grid_r.fill(0.7)
    # Floating 0.006 K above the band costs about 180. Fan cost is about
    # 278 before trim and 69 after trim. There is no coil or chiller cost.
    temp = np.array([297.006])
    args = (
        np.array([0]), temp, np.array([293.0]), np.array([297.0]),
        np.zeros(1), temp.copy(), 260.0, 332.0, np.array([2.0]), True,
    )
    assert r04._dispatch(*args)["run"] == 0
    selected = r05._dispatch(*args)
    assert selected["run"] == 1
    assert selected["pressure"] == 200.0
    np.testing.assert_allclose(selected["damper"], [0.2])
    np.testing.assert_array_equal(selected["coil"], [0.0])
    assert selected["miss"] == 0.0
    assert r05.experiment_diagnostics()["off_to_on"] == 1


@pytest.mark.parametrize(
    "pressure,zone_temperature,rated_flow,should_trim",
    [(800.0, 291.0, 1.7, True), (200.0, 291.0, 1.7, False), (800.0, 277.0, 0.5, False)],
    ids=["all-zone-flow", "pressure-floor", "fully-open"],
)
def test_fixed_grid_row_keeps_thermal_fields_and_every_zone_flow(
    pressure, zone_temperature, rated_flow, should_trim,
):
    meta, _, _ = _layout([[1, 2, 3]])
    inherited = Team3HeatBalancePolicy(meta)
    r05 = Team3PostTrimRankingPolicy(meta)
    for policy in (inherited, r05):
        policy.grid_p.fill(pressure)
        policy.grid_s.fill(305.0)
        policy.grid_r.fill(0.7)
    args = _dispatch_args(zone_temperature=zone_temperature, rated_flow=rated_flow)
    original = inherited._dispatch(*args)
    selected = r05._dispatch(*args)
    assert original["run"] == selected["run"] == 1
    assert original["coil"][0] > 0.0
    assert original.keys() == selected.keys()
    for key in original.keys() - {"pressure", "damper"}:
        np.testing.assert_array_equal(selected[key], original[key])
    assert (selected["pressure"] < original["pressure"]) == should_trim

    old_flows, _ = _air_and_fan(pressure, original["damper"], args[8], original["recirc"])
    new_flows, _ = _air_and_fan(selected["pressure"], selected["damper"], args[8], selected["recirc"])
    np.testing.assert_allclose(new_flows, old_flows, rtol=1e-12)
    diag = r05.experiment_diagnostics()
    assert diag["rank_changed"] == diag["off_to_on"] == 0
    assert diag["rank_evaluations"] == diag["on_plans"] == 1
    assert diag["trimmed_plans"] == int(should_trim)


@pytest.mark.parametrize("pressure_trim_enabled", [True, False])
def test_ranking_flag_off_is_bit_exact_r04(pressure_trim_enabled):
    meta, obs, _ = _layout([[1, 3, 4], [2, 5]], different_normalizers=True)
    r04 = Team3FlowPreservingPressurePolicy(meta, pressure_trim_enabled=pressure_trim_enabled)
    r05 = Team3PostTrimRankingPolicy(
        meta, ranking_trim_enabled=False, pressure_trim_enabled=pressure_trim_enabled,
    )
    for policy in (r04, r05):
        policy.grid_p.fill(800.0)
    readings = [obs.copy() for _ in range(4)]
    for step, reading in enumerate(readings):
        reading[0] += np.float32(step * 0.03)
    readings.append(np.array([], dtype=np.float32))
    for reading in readings:
        expected, actual = r04.get_action(reading), r05.get_action(reading)
        for key, expected_value in expected.items():
            assert actual[key].shape == expected_value.shape
            assert actual[key].dtype == expected_value.dtype
            assert actual[key].tobytes() == expected_value.tobytes()
    assert r05.experiment_diagnostics() == {
        **r04.experiment_diagnostics(), "rank_evaluations": 0, "rank_changed": 0, "off_to_on": 0,
    }


def test_enabled_r05_keeps_action_contract_and_reset_fresh_parity():
    meta, obs, _ = _layout([[1, 3, 4], [2, 5]], different_normalizers=True)
    policy = Team3PostTrimRankingPolicy(meta)
    policy.grid_p.fill(800.0)
    original = obs.tobytes()
    action = policy.get_action(obs)
    assert obs.tobytes() == original
    continuous, discrete = action["continuous_action"], action["discrete_action"]
    assert continuous.shape == (meta["n_continuous_action"],)
    assert discrete.shape == (meta["n_discrete_action"],)
    assert continuous.dtype == np.float32 and discrete.dtype == np.int32
    assert np.all(np.isfinite(continuous)) and np.all(np.abs(continuous) <= 1.0)
    assert np.all(np.isin(discrete, [0, 1]))
    assert policy.experiment_diagnostics()["rank_evaluations"] > 0
    bad = np.array([], dtype=np.float32)
    _assert_same_action(policy.get_action(bad), action)

    policy.reset()
    fresh = Team3PostTrimRankingPolicy(meta)
    fresh.grid_p.fill(800.0)
    assert policy.experiment_diagnostics() == fresh.experiment_diagnostics()
    assert policy.experiment_diagnostics()["rank_evaluations"] == 0
    _assert_same_action(policy.get_action(bad), fresh.get_action(bad))
    _assert_same_action(policy.get_action(obs), fresh.get_action(obs))
    assert policy.experiment_diagnostics() == fresh.experiment_diagnostics()
