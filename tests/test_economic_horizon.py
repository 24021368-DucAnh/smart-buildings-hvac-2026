"""Independent heat-balance, state, planner and package checks for R22."""

import copy
import json
import math

import numpy as np
import pytest

from team.research.nmindui_20261209.economic_horizon import Team3EconomicHorizonPolicy
from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout, _dispatch_args


def _toy():
    meta, obs, _ = _layout([[1, 2, 3]])
    p = Team3EconomicHorizonPolicy(meta)
    p.gain[:] = .002
    p.coupling[:] = 10.
    p.horizon_active = True
    args = list(_dispatch_args())
    args[1] = np.array([293., 295., 295.5])
    args[4] = np.array([-100., 0., 0.])
    args[5] = args[1].copy()
    return p, args, obs


def test_fixed_operating_point_matches_frozen_zone_solver_and_heat_balance():
    p, a, _ = _toy()
    p.grid_p, p.grid_s, p.grid_r = np.array([800.]), np.array([298.]), np.array([.7])
    baseline = Team3HeatBalancePolicy._dispatch(p, *a)
    assert baseline['run'] == 1
    z, temp, lo, hi, load, mass, outside, water, flow, _ = a
    controls = np.array([[math.log(4.)/math.log(10.), .65, 1., 0.]])
    plan = p._stage(z, temp[None], mass[None], load, lo, hi, outside, water,
                    flow, p.last_flow[z][None], controls, (0., 0., False))
    for key in ('conductance', 'supply', 'coil', 'damper'):
        np.testing.assert_allclose(plan[key][0], baseline[key], rtol=1e-12, atol=1e-10)
    predicted = p._predict(z, temp, mass, load, baseline)
    c, q = baseline['conductance'], baseline['coil']
    expected = (temp/.002+q+c*baseline['supply']+10.*mass+load)/(1./.002+c+10.)
    np.testing.assert_allclose(predicted, expected, atol=1e-12)


def test_rollout_does_not_mutate_real_learner_or_inputs():
    p, a, _ = _toy()
    before = [copy.deepcopy(getattr(p, key)) for key in ('gain', 'mass', 'load', 'applied', 'last_flow', 'stats', 'k')]
    arrays = [x.copy() for x in a if isinstance(x, np.ndarray)]
    profiles = np.full((3, p.HORIZON, 4), .3)
    out = p._rollout(*a[:-1], profiles)
    assert out[0].shape == (3,)
    assert np.isfinite(out[0]).all()
    for key, old in zip(('gain', 'mass', 'load', 'applied', 'last_flow', 'stats', 'k'), before):
        np.testing.assert_equal(getattr(p, key), old)
    for new, old in zip([x for x in a if isinstance(x, np.ndarray)], arrays):
        np.testing.assert_array_equal(new, old)


@pytest.mark.parametrize('other_running', [False, True])
@pytest.mark.parametrize('coil_request', [.5, 1., 1.5])
def test_reference_applies_executor_low_heat_cutoff_without_mutating_proposal(other_running, coil_request):
    meta, _, _ = _layout([[1, 2, 3], [4]])
    p = Team3EconomicHorizonPolicy(meta)
    _, a, _ = _toy()
    group = a[0]
    base = Team3HeatBalancePolicy._dispatch(p, *a)
    base['coil'] = np.full(3, coil_request)
    if other_running:
        heat = np.array([0., 0., 0., 2.])
        p.applied.append((np.zeros(4), np.full(4, 290.), heat, True, np.full(4, 294.)))
    profile = np.full((1, p.HORIZON, 4), .3)
    output = p._rollout(*a[:-1], profile, first_override=base)
    expected = base['coil'] if other_running or coil_request > 1. else np.zeros(3)
    np.testing.assert_array_equal(output[1]['coil'][0], expected)
    np.testing.assert_array_equal(base['coil'], np.full(3, coil_request))


def test_uncertainty_and_terminal_checks_reject_comfort_and_price_storage_debt():
    p, a, _ = _toy()
    profiles = np.full((2, p.HORIZON, 4), .3)
    result = p._rollout(*a[:-1], profiles)
    reference = tuple(value[:1] if isinstance(value, np.ndarray) else value for value in result)
    # Use identical states as the reference, then violate each guard separately.
    equal = list(result)
    for i in (2, 3, 4): equal[i] = np.repeat(result[i][:1], 2, axis=0)
    assert p._admissible(*a[:6], tuple(equal), reference).all()
    worse = copy.deepcopy(equal)
    worse[2][1, 0] = p.comfort[0]-2.
    assert not p._admissible(*a[:6], tuple(worse), reference)[1]
    debt = copy.deepcopy(equal)
    # First zone passively cools; lower terminal mass borrows thermal storage.
    debt[4][1, 0] -= .1
    assert p._admissible(*a[:6], tuple(debt), reference)[1]
    penalty = p._terminal_debt(*a[:6], tuple(debt), reference)
    np.testing.assert_allclose(penalty, [0., 10./p.MASS_RATE*.1], atol=1e-10)


def test_stage_off_and_commands_stay_within_native_limits():
    p, a, _ = _toy()
    z, t, lo, hi, load, mass, outside, water, flow, _ = a
    controls = np.array([[0., 0., 0., 0.], [1., 1., 1., .5]])
    plans = p._stage(z, np.broadcast_to(t, (2, 3)), np.broadcast_to(mass, (2, 3)),
                     load, lo, hi, outside, water, flow, np.ones((2, 3)), controls, (0., 0., False))
    assert np.all((plans['pressure'] >= 0.) & (plans['pressure'] <= 2000.+1e-10))
    assert np.all((plans['damper'] >= .1) & (plans['damper'] <= 1.))
    assert np.all(plans['coil'] >= 0.)
    warm = np.full((2, 3), 295.)
    off = p._stage(z, warm, warm, np.zeros(3), lo, hi, outside, water,
                   flow, np.ones((2, 3)), np.zeros((2, 4)), (0., 0., False))
    np.testing.assert_array_equal(off['run'], 0)


@pytest.mark.parametrize('groups', [[[1]], [[1, 2, 3], [4, 5]]])
def test_disabled_identity_and_deterministic_reset(groups):
    meta, obs, _ = _layout(groups)
    a = Team3FlowPreservingPressurePolicy(meta)
    b = Team3EconomicHorizonPolicy(meta, horizon_enabled=False)
    for _ in range(2):
        a.reset(); b.reset()
        for _ in range(12):
            x, y = a.get_action(obs), b.get_action(obs)
            for key in x: np.testing.assert_array_equal(x[key], y[key])
            for key in ('gain', 'mass', 'load', 'noise', 'k'): np.testing.assert_equal(getattr(a, key), getattr(b, key))
        assert b.horizon_evaluations == 0
    p, args, _ = _toy()
    a = p._dispatch(*args)
    p.reset(); p.gain[:] = .002; p.coupling[:] = 10.; p.horizon_active = True
    b = p._dispatch(*args)
    for key in a: np.testing.assert_array_equal(a[key], b[key])


def test_settled_schedule_gate_and_no_extra_observer_updates(monkeypatch):
    meta, obs, _ = _layout([[1, 2, 3]])
    p = Team3EconomicHorizonPolicy(meta)
    for hour, expected in ((6.5, False), (12., True), (18.5, False)):
        p._targets(obs, np.full(3, 294.), hour, 0)
        assert p.horizon_active is expected
    calls = []
    old = p._observe
    def observe(reading):
        calls.append(1)
        old(reading)
    monkeypatch.setattr(p, '_observe', observe)
    for _ in range(4): p.get_action(obs)
    assert len(calls) == 4 and p.k == 4
    assert p.stats.get('guarded_steps', 0) == 0


def test_embedded_planner_matches_local(tmp_path):
    manifest = builder.build(tmp_path/'package', policy='r22')
    notebook = json.loads((tmp_path/'package'/manifest['notebook']).read_text())
    scope = {}
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code' and cell['id'] not in ('bootstrap', 'official-server'):
            exec(compile(''.join(cell['source']), cell['id'], 'exec'), scope)
    a, args, _ = _toy()
    meta, _, _ = _layout([[1, 2, 3]])
    b = scope['Team3EconomicHorizonPolicy'](meta)
    b.gain[:] = .002; b.coupling[:] = 10.; b.horizon_active = True
    for _ in range(3):
        x, y = a._dispatch(*args), b._dispatch(*args)
        for key in x: np.testing.assert_array_equal(x[key], y[key])
    assert a.horizon_evaluations == 3
    assert a.horizon_selected == b.horizon_selected
