"""R41 learning, clock, disabling and scenario invariants. Team 3, AI-assisted."""
import numpy as np
import pytest
from test_closing_step import sample, equal_actions
from test_deadline_start import morning
from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy
from team.research.nmindui_20261209.conformal_thermal_mpc import (
    OnlineConformalThermalLearner as Learner, Team3ConformalThermalMPCPolicy as R41,
    Team3ConformalThermalPhysicsPolicy as Physics, extract_zone_graph,
)


@pytest.mark.parametrize('cls', [R41, Physics])
def test_close_is_per_ahu_even_without_explicit_reset(cls):
    meta, before = sample(10)
    p = cls(meta)
    for _ in range(2):
        assert not p.closing_enabled and not p.coast_checks
        p.get_action(before)
        assert not p.at_closing_step
        p.get_action(sample(5)[1])
        assert p.at_closing_step and p.coast_checks == 2
        assert p.coast_checks == p.coast_closed_ahus + p.coast_kept_ahus
        assert not p.closing_steps and not p.stats.get('guarded_steps')
        p.reset()
        assert not p.learner.transitions and p.learner.pending is None


@pytest.mark.parametrize('bad', ['gap','temp','clock','soon','weather'])
def test_no_premature_close(bad):
    meta, before = sample(15 if bad == 'gap' else 10)
    p = R41(meta)
    p.get_action(before)
    x = sample(5)[1]
    if bad == 'temp':
        x[0] = np.nan
    if bad == 'weather':
        x[3] = np.nan
    if bad == 'clock':
        x[-5:-3] *= .25
    if bad == 'soon':
        x[-1] = 1.
    p.get_action(x)
    assert not p.coast_checks and not p.closing_steps and not p.stats.get('guarded_steps')


def test_physics_ablation_and_shadow_match_original_with_global_close_off():
    meta, _ = sample(10)
    ref = Team3HeatedReleasePolicy(meta)
    ref.closing_enabled = False
    a, b = [cls(meta, coast_close_enabled=False, precool_mpc_enabled=False) for cls in (R41,Physics)]
    for m in range(600,0,-5):
        x = sample(m)[1]
        expected = ref.get_action(x)
        for p in (a,b):
            equal_actions(expected,p.get_action(x))
            assert not p.stats.get('guarded_steps')
    assert a.learner.transitions == 118 and b.learner.transitions == 0
    assert a.learner.n_scored == 22*a.nz


def test_delayed_unclipped_errors_and_pinball():
    p = Learner(1,np.eye(1),np.ones(1))
    p.SCORE_WARMUP = 0
    def feed(t):
        v = np.array([t])
        p.observe_and_stage(v,v,v,np.zeros(1),np.zeros(1))
    feed(290.)
    assert p.n_scored == 0
    feed(293.)
    assert p.n_scored == 1 and p.metrics()['ml_mae_mix_K'] == 3.
    assert p.q_plus[0] == pytest.approx(.0435) and p.q_minus[0] == pytest.approx(.0285)
    assert p.theta[0,0] == pytest.approx(3./(3./.08*p.lam+1.))
    assert p.metrics()['ml_interval_coverage'] == 0
    feed(np.nan)
    feed(297.)
    assert p.n_scored == 1 and p.invalid_steps == 1


def test_graph_and_pure_batched_prediction():
    w,e = extract_zone_graph([[0,1,0,1,0]],3,['room_1','room_2','room_3'])
    np.testing.assert_allclose(w,[[0,1,0],[.5,0,.5],[0,1,0]])
    p = Learner(3,w,e)
    p.transitions = 60
    p.theta[:,3] = .1
    z = np.array([0,1])
    t = np.array([[294.,295.],[296.,298.]])
    old = [a.copy() for a in (p.P,p.theta,p.hedge_loss,p.q_plus,p.q_minus)]
    def pred(temp):
        return p.predict_residual(z,temp,temp,300.,np.zeros_like(temp),np.zeros_like(temp),
                                  full_temp=np.array([294.,295.,292.]))
    np.testing.assert_allclose(pred(t),np.stack([pred(row) for row in t]))
    assert pred(t)[0,0] == pytest.approx(.01)
    for before,after in zip(old,(p.P,p.theta,p.hedge_loss,p.q_plus,p.q_minus),strict=True):
        np.testing.assert_array_equal(before,after)


@pytest.mark.parametrize('cls', [R41, Physics])
def test_cool_scenario_runs_without_fallback(cls):
    meta,x = morning(5.5)
    p = cls(meta)
    p.learner.transitions = 100
    x[:3] = 303.
    x[3:5] = 307.
    a = p.get_action(x)
    assert p.precool_checks and p.steps_to_open == 6
    assert not p.stats.get('guarded_steps')
    assert np.max(abs(a['continuous_action'])) <= 1.
