"""Tests for R38 online recursive Ridge forecaster and two-step closing gate."""

import numpy as np
import pytest

from conftest import assert_equal_actions, closing_obs
from team.hvac import AdaptiveDispatchPolicy, HeatForecaster, HourlyHeatPolicy


def test_future_inputs_cannot_change_issued_prediction():
    def replay(future_value):
        model = HeatForecaster()
        for t in range(84):
            result = model.observe(t, 0.25 if t <= 71 else future_value, 0.0, 0.0, 0.0)
            if t < 83:
                assert result is None
        assert model.scores[0][-1] == pytest.approx(future_value)
        return result

    assert replay(0.15) == replay(0.91)


def test_recursive_ridge_matches_closed_form_solution():
    model = HeatForecaster()
    rng = np.random.default_rng(138).random((140, 4))
    X = np.column_stack([
        np.ones(len(rng)),
        rng[:, 0],
        np.diff(rng[:, 0], prepend=rng[0, 0]),
        rng[:, 1] / 5.0,
        rng[:, 2:],
    ])
    for t, row in enumerate(rng):
        pred = model.observe(t, *row)
        if t >= 83:
            past = X[: t - 23]
            y = [rng[j + 1 : j + 13, 0].mean() for j in range(len(past))]
            coef = np.linalg.solve(past.T @ past + np.eye(6), past.T @ y)
            assert pred[0] == pytest.approx(np.clip(X[t - 12] @ coef, 0.0, 1.0))
            assert pred[1] == rng[t - 12, 0]
            assert model.scores[-1][-1] == pytest.approx(rng[t - 11 : t + 1, 0].mean())

    model.observe(None, 0.0, 0.0, 0.0, 0.0)
    count = model.labels
    for t in range(12):
        assert model.observe(t, 0.4, 0.0, 0.0, 0.0) is None
    assert model.labels == count


@pytest.mark.parametrize("method", ["off", "ridge", "hold"])
def test_warmup_and_reset_match_m46(method):
    meta, _ = closing_obs(10)
    policy = HourlyHeatPolicy(meta, method=method)
    ref = AdaptiveDispatchPolicy(meta, closing_enabled=False)
    for minutes in (20, 15, 10, 5):
        obs = closing_obs(minutes)[1]
        assert_equal_actions(policy.get_action(obs), ref.get_action(obs))
    assert not policy.stats.get("guarded_steps") and policy.closing_steps == 0
    policy.reset()
    assert policy.predictor.labels == 0 and not policy.votes


@pytest.mark.parametrize("method,expected", [("ridge", 1), ("hold", 1), ("off", 0)])
def test_heating_day_enables_closing_after_sustained_demand(method, expected):
    meta, _ = closing_obs(10)
    policy = HourlyHeatPolicy(meta, method=method)
    for minute in range(600, 0, -5):
        obs = closing_obs(minute)[1]
        obs[:3] = 289.0
        action = policy.get_action(obs)
    assert not policy.stats.get("guarded_steps")
    assert policy.closing_steps == expected
    if expected:
        assert not action["discrete_action"].any()
    policy.reset()
    assert policy.predictor.labels == 0 and not policy.votes and not policy.closing_enabled


@pytest.mark.parametrize("method", ["ridge", "hold"])
def test_single_vote_at_1855_does_not_close_shift(method):
    meta, _ = closing_obs(10)
    policy = HourlyHeatPolicy(meta, method=method)
    for minute in range(600, 0, -5):
        obs = closing_obs(minute)[1]
        # Warm through 17:45 keeps 17:50 forecast <= 0.5 (18:50); cold at 17:50 pushes 17:55 > 0.5 (18:55).
        obs[:3] = 298.0 if 75 <= minute <= 120 else 289.0
        action = policy.get_action(obs)
    idx = 1 + int(method == "hold")
    assert policy.predictor.scores[-2][idx] <= 0.5 < policy.predictor.scores[-1][idx]
    assert len(policy.votes) == 1 and policy.votes[0][-1] is True
    assert policy.closing_steps == 0 and action["discrete_action"].any()
