"""Public behavior of the R42 decision layer."""
import numpy as np
import pytest

from test_closing_step import sample
from team.research.nmindui_20261209.conformal_thermal_mpc import Team3ConformalThermalMPCPolicy as R41
from team.research.nmindui_20261209.trust_decision import Team3TrustPolicy as R42


def test_disabled_matches_r41_bytes_across_resets():
    meta, _ = sample(10)
    ref, test = R41(meta), R42(meta, decision_enabled=False)
    for _ in range(2):
        ref.reset()
        test.reset()
        for minute in range(600, 0, -5):
            obs = sample(minute)[1]
            obs[:3] = 289.
            expected, actual = ref.get_action(obs), test.get_action(obs)
            for key in expected:
                assert actual[key].dtype == expected[key].dtype
                assert actual[key].shape == expected[key].shape
                assert actual[key].tobytes() == expected[key].tobytes()
        assert not test.stats.get("guarded_steps")
        assert test.coast_checks == ref.coast_checks == 2


def test_recent_errors_follow_delayed_label_and_stay_finite():
    from team.research.nmindui_20261209.trust_decision import ForecastTrust

    trust = ForecastTrust(2)
    np.testing.assert_array_equal(trust.weights, np.full((2, 2), .5))
    trust.observe(np.array([294., 291.]), np.array([293., 291.]), np.array([294., 292.]))
    np.testing.assert_allclose(trust.errors, [[.05, 0], [0, .05]])
    np.testing.assert_allclose(trust.weights[0], [.26894142137, .73105857863])
    trust.observe(np.zeros(2), np.zeros(2), np.zeros(2))
    assert trust.errors[0, 0] == pytest.approx(.0475)
    trust.observe(np.zeros(2), np.array([1e6, 0]), np.array([0, 1e6]))
    np.testing.assert_array_equal(trust.weights, [[0., 1.], [1., 0.]])
    trust.observe(np.zeros(2), np.array([np.nan, 0]), np.zeros(2))
    np.testing.assert_array_equal(trust.weights, np.full((2, 2), .5))


def test_only_mature_labels_are_used_and_reset_removes_history():
    meta, obs = sample(10)
    policy = R42(meta)
    for count in [0, 0, 1, 2]:
        policy.get_action(obs)
        assert policy.experiment_diagnostics()['trust_labels'] == count
    policy.reset()
    assert policy.experiment_diagnostics()['trust_labels'] == 0
    fresh = R42(meta)
    for m in range(600, 0, -5):
        x = sample(m)[1]
        x[:3] = 289.
        a, b = policy.get_action(x), fresh.get_action(x)
        assert all(a[k].tobytes() == b[k].tobytes() for k in a)
    assert policy.experiment_diagnostics()['trust_labels'] == 118
    assert not policy.stats.get("guarded_steps")


def test_decision_uses_both_cost_and_confidence_with_a_per_zone_veto():
    from team.research.nmindui_20261209.trust_decision import prefer_proposal

    # Penalty is 30,000 W/K. The model trusted most changes which plan wins.
    risk = np.array([[[.10, .00]], [[.00, .10]]])
    assert prefer_proposal([10, 11], risk, np.array([[.9, .1]]))
    assert not prefer_proposal([10, 11], risk, np.array([[.1, .9]]))
    assert not prefer_proposal([10, 10], risk, np.array([[.5, .5]]))
    assert not prefer_proposal([10, 5000], risk, np.array([[.9, .1]]))
    # Even a large saving cannot justify a worse worst case in one room.
    risk[1, 0, 1] = .11
    assert not prefer_proposal([5000, 0], risk, np.array([[.9, .1]]))
    assert not prefer_proposal([10, np.nan], risk, np.array([[.9, .1]]))


def test_closing_disagreement_defaults_to_m50_during_warmup_then_scores_both():
    from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy as M50

    meta, _ = sample(10)
    for duration in [10, 600]:
        r42, m50, r41 = R42(meta), M50(meta), R41(meta)
        for minute in range(duration, 0, -5):
            x = sample(minute)[1]
            x[:3] = 300.
            actual, base, proposal = [p.get_action(x) for p in (r42, m50, r41)]
        d = r42.experiment_diagnostics()
        assert not r42.stats.get("guarded_steps")
        assert d['decision_close_checks'] == 2
        assert not base['discrete_action'].any()
        assert proposal['discrete_action'].any()
        if duration == 10:
            assert all(actual[k].tobytes() == base[k].tobytes() for k in base)
        else:
            assert d['decision_scored'] == 2
            assert d['decision_close_selected'] == sum(actual['discrete_action'][:2])


def test_warmup_rejects_cooling_delay_and_disabled_policy_preserves_it():
    from test_deadline_start import morning
    from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy as M50

    meta, obs = morning(5.5)
    obs[:3], obs[3:5] = 300., 301.
    enabled = R42(meta)
    actual, base, proposal, disabled = [p.get_action(obs) for p in (
        enabled, M50(meta), R41(meta), R42(meta, decision_enabled=False))]
    assert not np.array_equal(base['discrete_action'], proposal['discrete_action'])
    for k in base:
        assert actual[k].tobytes() == base[k].tobytes()
        assert disabled[k].tobytes() == proposal[k].tobytes()
    assert enabled.experiment_diagnostics()['decision_cool_checks'] == 2
    assert not enabled.stats.get("guarded_steps")


def test_no_trust_in_missing_outdoor_sensor_at_close():
    from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy as M50

    meta, _ = sample(10)
    enabled, base = R42(meta), M50(meta)
    for m in [10, 5]:
        x = sample(m)[1]
        x[:3] = 300.
        x[3] = np.nan
        a, b = enabled.get_action(x), base.get_action(x)
    assert not enabled.stats.get('guarded_steps')
    assert not b['discrete_action'].any()
    assert all(a[k].tobytes() == b[k].tobytes() for k in b)
