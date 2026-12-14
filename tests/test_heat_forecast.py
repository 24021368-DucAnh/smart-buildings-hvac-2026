"""Check the delayed label, batch equivalence, causal gate and M46 fallback."""
import numpy as np
import pytest

from test_closing_step import sample, equal_actions
from team.research.nmindui_20261209.heat_forecast import HeatForecaster, Team3HeatForecastPolicy
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy


def test_future_cannot_change_prediction():
    def play(value):
        m = HeatForecaster()
        for t in range(84):
            result = m.observe(t, .25 if t<=71 else value, 0., 0., 0.)
            if t<83:
                assert result is None
        assert m.scores[0][-1] == pytest.approx(value)
        return result
    assert play(.15) == play(.91)


def test_matches_independent_ridge_with_delayed_targets():
    m = HeatForecaster()
    r = np.random.default_rng(138).random((140, 4))
    X = np.column_stack([np.ones(len(r)), r[:,0], np.diff(r[:,0], prepend=r[0,0]),
                         r[:,1]/5., r[:,2:]])
    for t, row in enumerate(r):
        pred = m.observe(t, *row)
        if t >= 83:
            past = X[:t-23]
            y = [r[j+1:j+13,0].mean() for j in range(len(past))]
            coef = np.linalg.solve(past.T@past + np.eye(6), past.T@y)
            assert pred[0] == pytest.approx(np.clip(X[t-12]@coef,0,1))
            assert pred[1] == r[t-12,0]
            assert m.scores[-1][-1] == pytest.approx(r[t-11:t+1,0].mean())
    m.observe(None,0,0,0,0)
    count=m.labels
    for t in range(12):
        assert m.observe(t,.4,0,0,0) is None
    assert m.labels == count


@pytest.mark.parametrize('method',['off','ridge','hold'])
def test_warmup_and_reset_match_m46(method):
    meta,_=sample(10)
    p=Team3HeatForecastPolicy(meta,method=method)
    ref=Team3RecoveryPolicy(meta)
    for minutes in (20,15,10,5):
        obs=sample(minutes)[1]
        equal_actions(p.get_action(obs),ref.get_action(obs))
    assert not p.stats.get('guarded_steps') and p.closing_steps==0
    p.reset()
    assert p.predictor.labels==0 and not p.votes


@pytest.mark.parametrize('method,expected',[('ridge',1),('hold',1),('off',0)])
def test_get_action_heating_day(method,expected):
    meta,_=sample(10)
    p=Team3HeatForecastPolicy(meta,method=method)
    for minute in range(600,0,-5):
        obs=sample(minute)[1]
        obs[:3]=289.
        action=p.get_action(obs)
    assert not p.stats.get('guarded_steps')
    assert p.closing_steps==expected
    if expected:
        assert not action['discrete_action'].any()
    p.reset()
    assert p.predictor.labels==0 and not p.votes and not p.closing_enabled


@pytest.mark.parametrize('method', ['ridge', 'hold'])
def test_single_step_vote_at_1855_does_not_close_shift(method):
    meta, _ = sample(10)
    p = Team3HeatForecastPolicy(meta, method=method)
    for minute in range(600, 0, -5):
        obs = sample(minute)[1]
        # Warm through 17:45 (minute=75) keeps 17:50 forecast <= 0.5 (evaluated at 18:50);
        # cold again from 17:50 (minute=70) pushes 17:55 forecast > 0.5 (evaluated at 18:55).
        obs[:3] = 298. if 75 <= minute <= 120 else 289.
        action = p.get_action(obs)
    assert not p.stats.get('guarded_steps')
    idx = 1 + int(method == 'hold')
    assert p.predictor.scores[-2][idx] <= .5 < p.predictor.scores[-1][idx]
    assert len(p.votes) == 1 and p.votes[0][-1] is True
    assert p.closing_steps == 0
    assert action['discrete_action'].any()
