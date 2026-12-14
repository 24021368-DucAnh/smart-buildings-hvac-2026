"""Tests for M50 heated release and R41 Huber-RLS + Hedge + Pinball Thermal MPC."""

import numpy as np
import pytest

from conftest import assert_equal_actions, closing_obs, morning_obs
from team.hvac import (
    AdaptiveDispatchPolicy,
    HeatedReleasePolicy,
    OnlineThermalLearner,
    ThermalMPCPolicy,
    ThermalPhysicsPolicy,
    extract_zone_graph,
)


def test_heated_release_disabled_matches_service_cycle():
    meta, obs = closing_obs(10)
    policy = HeatedReleasePolicy(meta, confidence_enabled=False)
    ref = AdaptiveDispatchPolicy(meta, closing_enabled=True)
    for _ in range(2):
        for step in (np.r_[morning_obs()[1], 1.0].astype(np.float32), obs, closing_obs(5)[1]):
            assert_equal_actions(policy.get_action(step), ref.get_action(step))
        assert policy.closing_steps == ref.closing_steps == 1
        policy.reset()
        ref.reset()


@pytest.mark.parametrize(
    "heat,expected",
    [
        ([2000.0] * 4, True),
        ([1.0] * 4, False),
        ([2000.0, 0.0, 2000.0, 2000.0], False),
        ([2000.0] * 3, False),
        ([np.nan] * 4, False),
    ],
)
def test_heated_release_protects_only_after_four_warm_steps(heat, expected, monkeypatch):
    meta, obs = closing_obs(10)
    policy = HeatedReleasePolicy(meta)
    policy.recent_scores = [np.full(3, 0.6)] * 4
    policy.applied = [(None, None, np.array([v, 0.0, v])) for v in heat]
    monkeypatch.setattr(AdaptiveDispatchPolicy, "_sense", lambda self, o: self.released.fill(True))
    monkeypatch.setattr(policy, "_departure_scores", lambda: np.array([0.8, 0.8, 1.3]))
    policy._sense(obs)
    assert list(policy.unconfirmed) == [expected, False, False]
    assert policy.blocked_releases == int(expected)
    # Existing protection is never revoked if heating later stops.
    policy.applied = []
    policy._sense(obs)
    assert list(policy.unconfirmed) == [expected, False, False]
    assert policy.released.all()
    policy.reset()
    assert not policy.unconfirmed.any() and policy.blocked_releases == 0


@pytest.mark.parametrize("cls", [ThermalMPCPolicy, ThermalPhysicsPolicy])
def test_per_ahu_close_resets_cleanly(cls):
    meta, before = closing_obs(10)
    policy = cls(meta)
    for _ in range(2):
        assert not policy.closing_enabled and not policy.coast_checks
        policy.get_action(before)
        assert not policy.at_closing_step
        policy.get_action(closing_obs(5)[1])
        assert policy.at_closing_step and policy.coast_checks == 2
        assert policy.coast_checks == policy.coast_closed_ahus + policy.coast_kept_ahus
        assert not policy.closing_steps and not policy.stats.get("guarded_steps")
        policy.reset()
        assert not policy.learner.transitions and policy.learner.pending is None


@pytest.mark.parametrize("bad", ["gap", "temp", "clock", "soon", "weather"])
def test_no_premature_close_on_invalid_boundary(bad):
    meta, before = closing_obs(15 if bad == "gap" else 10)
    policy = ThermalMPCPolicy(meta)
    policy.get_action(before)
    x = closing_obs(5)[1]
    if bad == "temp":
        x[0] = np.nan
    elif bad == "weather":
        x[3] = np.nan
    elif bad == "clock":
        x[-5:-3] *= 0.25
    elif bad == "soon":
        x[-1] = 1.0
    policy.get_action(x)
    assert not policy.coast_checks and not policy.closing_steps and not policy.stats.get("guarded_steps")


def test_shadow_mode_matches_m50_with_global_close_off():
    meta, _ = closing_obs(10)
    ref = HeatedReleasePolicy(meta, closing_enabled=False)
    r41 = ThermalMPCPolicy(meta, coast_close_enabled=False, precool_mpc_enabled=False)
    phys = ThermalPhysicsPolicy(meta, coast_close_enabled=False, precool_mpc_enabled=False)
    for m in range(600, 0, -5):
        obs = closing_obs(m)[1]
        expected = ref.get_action(obs)
        for policy in (r41, phys):
            assert_equal_actions(expected, policy.get_action(obs))
            assert not policy.stats.get("guarded_steps")
    assert r41.learner.transitions == 118 and phys.learner.transitions == 0
    assert r41.learner.n_scored == 22 * r41.nz


def test_learner_scores_unclipped_error_and_updates_pinball_quantiles():
    learner = OnlineThermalLearner(1, np.eye(1), np.ones(1))
    learner.SCORE_WARMUP = 0

    def feed(t):
        v = np.array([t])
        learner.observe_and_stage(v, v, v, np.zeros(1), np.zeros(1))

    feed(290.0)
    assert learner.n_scored == 0
    feed(293.0)
    assert learner.n_scored == 1 and learner.metrics()["ml_mae_mix_K"] == 3.0
    assert learner.q_plus[0] == pytest.approx(0.0435) and learner.q_minus[0] == pytest.approx(0.0285)
    assert learner.theta[0, 0] == pytest.approx(3.0 / (3.0 / 0.08 * learner.lam + 1.0))
    feed(np.nan)
    feed(297.0)
    assert learner.n_scored == 1 and learner.invalid_steps == 1


def test_zone_graph_and_pure_batched_prediction():
    w, e = extract_zone_graph([[0, 1, 0, 1, 0]], 3, ["room_1", "room_2", "room_3"])
    np.testing.assert_allclose(w, [[0, 1, 0], [0.5, 0, 0.5], [0, 1, 0]])
    learner = OnlineThermalLearner(3, w, e)
    learner.transitions = 60
    learner.theta[:, 3] = 0.1
    z = np.array([0, 1])
    t = np.array([[294.0, 295.0], [296.0, 298.0]])
    before = [a.copy() for a in (learner.P, learner.theta, learner.hedge_loss, learner.q_plus, learner.q_minus)]

    def pred(temp):
        return learner.predict_residual(
            z, temp, temp, 300.0, np.zeros_like(temp), np.zeros_like(temp),
            full_temp=np.array([294.0, 295.0, 292.0]),
        )

    np.testing.assert_allclose(pred(t), np.stack([pred(row) for row in t]))
    assert pred(t)[0, 0] == pytest.approx(0.01)
    for old, new in zip(before, (learner.P, learner.theta, learner.hedge_loss, learner.q_plus, learner.q_minus), strict=True):
        np.testing.assert_array_equal(old, new)


@pytest.mark.parametrize("cls", [ThermalMPCPolicy, ThermalPhysicsPolicy])
def test_precool_scenario_runs_without_fallback(cls):
    meta, x = morning_obs(5.5)
    policy = cls(meta)
    policy.learner.transitions = 100
    x[:3], x[3:5] = 303.0, 307.0
    action = policy.get_action(x)
    assert policy.precool_checks and policy.steps_to_open == 6
    assert not policy.stats.get("guarded_steps")
    assert np.max(abs(action["continuous_action"])) <= 1.0
