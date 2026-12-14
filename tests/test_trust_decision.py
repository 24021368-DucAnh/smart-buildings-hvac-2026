"""Tests for R42 trust-weighted decision layer."""

import numpy as np
import pytest

from conftest import closing_obs, morning_obs
from team.hvac import (
    ForecastTrust,
    HeatedReleasePolicy,
    ThermalMPCPolicy,
    TrustDecisionPolicy,
    prefer_proposal,
)


def test_disabled_matches_r41_bytes_across_resets():
    meta, _ = closing_obs(10)
    ref = ThermalMPCPolicy(meta)
    test = TrustDecisionPolicy(meta, decision_enabled=False)
    for _ in range(2):
        ref.reset()
        test.reset()
        for minute in range(600, 0, -5):
            obs = closing_obs(minute)[1]
            obs[:3] = 289.0
            expected, actual = ref.get_action(obs), test.get_action(obs)
            for key in expected:
                assert actual[key].tobytes() == expected[key].tobytes()
        assert not test.stats.get("guarded_steps") and test.coast_checks == ref.coast_checks == 2


def test_forecast_trust_updates_and_resets_on_nonfinite():
    trust = ForecastTrust(2)
    np.testing.assert_array_equal(trust.weights, np.full((2, 2), 0.5))
    trust.observe(np.array([294.0, 291.0]), np.array([293.0, 291.0]), np.array([294.0, 292.0]))
    np.testing.assert_allclose(trust.errors, [[0.05, 0.0], [0.0, 0.05]])
    np.testing.assert_allclose(trust.weights[0], [0.26894142137, 0.73105857863])
    trust.observe(np.zeros(2), np.array([np.nan, 0.0]), np.zeros(2))
    np.testing.assert_array_equal(trust.weights, np.full((2, 2), 0.5))
    assert trust.count == 0


def test_prefer_proposal_uses_cost_weights_and_worst_case_veto():
    risk = np.array([[[0.10, 0.00]], [[0.00, 0.10]]])
    assert prefer_proposal([10, 11], risk, np.array([[0.9, 0.1]]))
    assert not prefer_proposal([10, 11], risk, np.array([[0.1, 0.9]]))
    assert not prefer_proposal([10, 10], risk, np.array([[0.5, 0.5]]))
    risk[1, 0, 1] = 0.11
    assert not prefer_proposal([5000, 0], risk, np.array([[0.9, 0.1]]))
    assert not prefer_proposal([10, np.nan], risk, np.array([[0.9, 0.1]]))


def test_closing_disagreement_defaults_to_m50_during_warmup_then_scores():
    meta, _ = closing_obs(10)
    for duration in (10, 600):
        r42, m50, r41 = TrustDecisionPolicy(meta), HeatedReleasePolicy(meta), ThermalMPCPolicy(meta)
        for minute in range(duration, 0, -5):
            x = closing_obs(minute)[1]
            x[:3] = 300.0
            actual, base, proposal = [p.get_action(x) for p in (r42, m50, r41)]
        diag = r42.experiment_diagnostics()
        assert diag["decision_close_checks"] == 2
        assert not base["discrete_action"].any() and proposal["discrete_action"].any()
        if duration == 10:
            assert all(actual[k].tobytes() == base[k].tobytes() for k in base)
        else:
            assert diag["decision_scored"] == 2
            assert diag["decision_close_selected"] == sum(actual["discrete_action"][:2])


def test_warmup_rejects_cooling_delay_and_missing_outdoor_defaults_to_m50():
    meta, obs = morning_obs(5.5)
    obs[:3], obs[3:5] = 300.0, 301.0
    enabled = TrustDecisionPolicy(meta)
    actual, base, proposal = [
        p.get_action(obs) for p in (enabled, HeatedReleasePolicy(meta), ThermalMPCPolicy(meta))
    ]
    assert not np.array_equal(base["discrete_action"], proposal["discrete_action"])
    assert all(actual[k].tobytes() == base[k].tobytes() for k in base)
    assert enabled.experiment_diagnostics()["decision_cool_checks"] == 2

    meta2, _ = closing_obs(10)
    r42, m50 = TrustDecisionPolicy(meta2), HeatedReleasePolicy(meta2)
    for m in (10, 5):
        x = closing_obs(m)[1]
        x[:3], x[3] = 300.0, np.nan
        a, b = r42.get_action(x), m50.get_action(x)
    assert not b["discrete_action"].any()
    assert all(a[k].tobytes() == b[k].tobytes() for k in b)
