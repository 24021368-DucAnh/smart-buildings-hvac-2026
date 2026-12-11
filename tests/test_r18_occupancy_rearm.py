"""R18 return-ledger behavior using the unchanged R04 occupancy classifier."""

import copy

import numpy as np
import pytest

from team.research.nmindui_20261209.pressure_trim import (
    Team3FlowPreservingPressurePolicy,
)
from test_nmindui_pressure_trim import _assert_same_action, _layout


def _candidate(meta, **kwargs):
    from team.research.nmindui_20261209.occupancy_rearm import (
        Team3OccupancyRearmPolicy,
    )

    return Team3OccupancyRearmPolicy(meta, **kwargs)


def _reading(policy, obs, count, zone=None):
    """Supply one delayed sensor sample; the real classifier attributes it."""
    reading = obs.copy()
    reading[policy.count_col] = count
    policy.sensitivity = np.full(policy.nz, 0.001)
    policy.innovation = np.zeros(policy.nz)
    if zone is not None:
        policy.innovation[zone] = -0.07  # One person: 70 W * 0.001 K/W.
    policy._sense(reading)
    return reading


def _lunch_return(policy, obs):
    # Three credited departures at capacity two: room 1 empty, room 2 partial.
    policy.samples = [1.0] * 8
    _reading(policy, obs, 6)
    _reading(policy, obs, 5)
    _reading(policy, obs, 4, zone=0)
    _reading(policy, obs, 4, zone=0)
    _reading(policy, obs, 3)
    _reading(policy, obs, 3, zone=1)
    np.testing.assert_array_equal(policy.departures, [2, 1, 0])
    np.testing.assert_array_equal(policy.released, [True, False, False])
    assert policy._capacity() == 2
    # The new count is visible one call before its thermal transition is used.
    _reading(policy, obs, 6)
    return _reading(policy, obs, 6)


def _targets(policy, obs):
    return policy._targets(obs, np.full(policy.nz, 295.0), 12.0, 0)


def test_return_uses_delayed_transition_and_discards_complete_ledger():
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = _candidate(meta)
    policy.samples = [1.0] * 8
    _reading(policy, obs, 3)
    _reading(policy, obs, 2)
    _reading(policy, obs, 2, zone=0)
    assert policy.leaving and policy.released[0]
    _reading(policy, obs, 3)
    assert policy.experiment_diagnostics()["r18_rearm_events"] == 0
    assert policy.departures[0] == 1
    samples = policy.samples.copy()
    _reading(policy, obs, 3)
    assert not policy.day_off and not policy.leaving
    np.testing.assert_array_equal(policy.departures, [0, 0, 0])
    assert not policy.released.any()
    assert policy.samples == samples
    assert policy._capacity() == 1
    diag = policy.experiment_diagnostics()
    assert diag["r18_rearm_events"] == diag["r18_discarded_departures"] == 1
    assert diag["r18_released_zone_steps"] == diag["r18_decisions"] == 0


def test_return_keeps_occupied_targets_then_requires_fresh_capacity_two_credits():
    meta, obs, _ = _layout([[1, 2, 3]])
    baseline = Team3FlowPreservingPressurePolicy(meta)
    policy = _candidate(meta)
    returned = _lunch_return(policy, obs)
    _lunch_return(baseline, obs)
    assert baseline.day_off
    for actual, expected in zip(_targets(policy, returned), _targets(baseline, returned)):
        np.testing.assert_array_equal(actual, expected)
    low, high, now, engaged = _targets(policy, returned)
    np.testing.assert_allclose(low, [293.285] * 3)
    np.testing.assert_allclose(high, [297.015] * 3)
    assert now and engaged
    assert policy.experiment_diagnostics()["r18_discarded_departures"] == 3
    assert policy.experiment_diagnostics()["r18_released_zone_steps"] == 0

    for item in (baseline, policy):
        _reading(item, obs, 5)
        reading = _reading(item, obs, 5, zone=1)
    # Keeping the old partial credit would release room 2 one departure early.
    np.testing.assert_array_equal(policy.departures, [0, 1, 0])
    assert not policy.released.any()
    np.testing.assert_allclose(_targets(policy, reading)[0], [293.285] * 3)
    for item in (baseline, policy):
        _reading(item, obs, 4)
        reading = _reading(item, obs, 4, zone=1)
    np.testing.assert_array_equal(policy.departures, [0, 2, 0])
    np.testing.assert_array_equal(policy.released, [False, True, False])
    low, high, _, _ = _targets(policy, reading)
    np.testing.assert_allclose(low, [293.285, 290.15, 293.285])
    np.testing.assert_allclose(high, [297.015, 307.15, 297.015])
    np.testing.assert_allclose(_targets(baseline, reading)[0], [293.285] * 3)
    assert policy.stats["departures_credited"] == 5
    assert baseline.stats["departures_credited"] == 3
    assert policy.experiment_diagnostics()["r18_released_zone_steps"] == 1
    # Count only the actual one inherited target evaluation on each call.
    _targets(policy, reading)
    assert policy.experiment_diagnostics()["r18_released_zone_steps"] == 2


def test_arrival_without_prior_leaving_does_not_rearm():
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = _candidate(meta)
    for count in (1, 2, 2):
        _reading(policy, obs, count)
    assert not policy.day_off and not policy.leaving
    assert policy.experiment_diagnostics()["r18_rearm_events"] == 0


def test_two_zero_reset_ends_after_return_release_accounting():
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = _candidate(meta)
    _lunch_return(policy, obs)
    _reading(policy, obs, 0)
    _reading(policy, obs, 0)
    assert not policy.leaving and not policy.day_off
    assert not policy.departures.any() and not policy.released.any()
    # A later day's real departures can release a room, outside the phase.
    for count, zone in ((6, None), (6, None), (5, None), (5, 0), (4, None), (4, 0)):
        reading = _reading(policy, obs, count, zone)
    assert policy.released[0]
    _targets(policy, reading)
    assert policy.stats["released_zone_steps"] == 1
    assert policy.experiment_diagnostics()["r18_released_zone_steps"] == 0


@pytest.mark.parametrize("invalid", [np.nan, np.inf, -1.0, 1.25])
def test_invalid_sensor_cannot_rearm_and_ends_after_return_phase(invalid):
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = _candidate(meta)
    _lunch_return(policy, obs)
    _reading(policy, obs, invalid)
    assert policy.sense_dead and not policy.released.any()
    # Even a stale positive transition cannot revive a failed sensor.
    policy.count_1, policy.count_2 = 6, 3
    policy.leaving = policy.day_off = True
    _reading(policy, obs, 6)
    assert policy.day_off and policy.leaving
    assert policy.experiment_diagnostics()["r18_rearm_events"] == 1
    # Demonstrate the ended phase independently of the parent's sensor guard.
    policy.sense_dead = False
    policy.day_off = False
    policy.released[0] = True
    _targets(policy, obs)
    assert policy.stats["released_zone_steps"] == 1
    assert policy.experiment_diagnostics()["r18_released_zone_steps"] == 0


def test_absent_or_index_failed_sensor_does_not_rearm():
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = _candidate(meta)
    policy.count_1, policy.count_2 = 3, 2
    policy.leaving = policy.day_off = True
    policy.count_col = None
    policy._sense(obs)
    assert policy.day_off and policy.leaving
    assert policy.experiment_diagnostics()["r18_rearm_events"] == 0
    policy.count_col = len(obs) + 1
    with pytest.raises(IndexError):
        policy._sense(obs)
    assert policy.experiment_diagnostics()["r18_rearm_events"] == 0


def _assert_core_equal(left, right):
    # Compare every inherited field, including online learner and action history.
    def equal(actual, expected, key):
        if isinstance(expected, np.ndarray):
            np.testing.assert_array_equal(actual, expected, err_msg=key)
        elif isinstance(expected, dict):
            assert actual.keys() == expected.keys(), key
            for child in expected:
                equal(actual[child], expected[child], key + "." + str(child))
        elif isinstance(expected, (tuple, list)):
            assert len(actual) == len(expected), key
            for new_value, old_value in zip(actual, expected):
                equal(new_value, old_value, key)
        else:
            assert actual == expected, key

    for key, expected in right.__dict__.items():
        equal(left.__dict__[key], expected, key)


def test_disabled_full_action_model_replay_fallback_and_reset_match_r04():
    meta, obs, _ = _layout([[1, 3, 4], [2, 5]], different_normalizers=True)
    baseline = Team3FlowPreservingPressurePolicy(meta, pressure_trim_enabled=False)
    policy = _candidate(meta, occupancy_rearm_enabled=False, pressure_trim_enabled=False)
    _assert_core_equal(policy, baseline)
    for step, count in enumerate([6, 5, 5, 6, 6, 4, 4, 0, 0, 6, 6, 5, 5]):
        reading = obs.copy()
        reading[0] += np.float32(step * 0.02)
        reading[policy.count_col] = count
        _assert_same_action(policy.get_action(reading), baseline.get_action(reading))
        _assert_core_equal(policy, baseline)
    bad = np.array([], dtype=np.float32)
    _assert_same_action(policy.get_action(bad), baseline.get_action(bad))
    _assert_core_equal(policy, baseline)
    diag = policy.experiment_diagnostics()
    assert {k: v for k, v in diag.items() if k.startswith("r18_")} == {
        "r18_flag_enabled": 0, "r18_zone_count": 5, "r18_decisions": 0,
        "r18_rearm_events": 0, "r18_discarded_departures": 0,
        "r18_released_zone_steps": 0,
    }
    policy.reset()
    baseline.reset()
    _assert_core_equal(policy, baseline)
    _assert_same_action(policy.get_action(obs), baseline.get_action(obs))
    _assert_core_equal(policy, baseline)


def test_one_observer_and_sensor_call_per_real_decision_and_integer_reset_diagnostics(monkeypatch):
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = _candidate(meta)
    owner = Team3FlowPreservingPressurePolicy.__mro__[2]
    calls = {"_observe": 0, "_sense": 0, "_targets": 0}
    for name in calls:
        original = getattr(owner, name)

        def counted(self, *args, _original=original, _name=name):
            calls[_name] += 1
            return _original(self, *args)

        monkeypatch.setattr(owner, name, counted)
    for _ in range(5):
        policy.get_action(obs)
    assert calls == {"_observe": 5, "_sense": 5, "_targets": 5}
    assert policy.experiment_diagnostics()["r18_decisions"] == 5
    policy.get_action(np.array([], dtype=np.float32))
    assert policy.experiment_diagnostics()["r18_decisions"] == 5
    assert policy.stats["guarded_steps"] == 1
    _lunch_return(policy, obs)
    policy.reset()
    diag = policy.experiment_diagnostics()
    expected = {"r18_flag_enabled": 1, "r18_zone_count": 3, "r18_decisions": 0,
                "r18_rearm_events": 0, "r18_discarded_departures": 0,
                "r18_released_zone_steps": 0}
    assert {key: diag[key] for key in expected} == expected
    assert all(type(diag[key]) is int for key in expected)
    fresh = _candidate(copy.deepcopy(meta))
    _assert_same_action(policy.get_action(obs), fresh.get_action(obs))
    assert policy.experiment_diagnostics() == fresh.experiment_diagnostics()
