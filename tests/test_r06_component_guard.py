"""R06 component dominance contracts. Execution is delegated to the user."""
import numpy as np
import pytest
from team.research.nmindui_20261209.guarded_rank import Team3ComponentGuardPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from test_nmindui_pressure_trim import _layout, _assert_same_action


def fixture(coil=None, miss=None, chiller=None, off=1500.):
    meta, _, _ = _layout([[1, 2]])
    policy = Team3ComponentGuardPolicy(meta)
    args = [np.array([400., 800.]), np.full(2, .7),
            np.array([[1., .2], [.2, .5]]), np.full(2, .5*policy.AIR_WK),
            np.array([20., 20.] if chiller is None else chiller),
            np.array([[10., 0.], [9., 0.]] if coil is None else coil),
            np.array([[.001, 0.], [.001, 0.]] if miss is None else miss), off]
    return policy, args


def test_accepts_strict_component_dominance():
    policy, args = fixture()
    snapshots = [a.copy() for a in args[:-1]]
    assert policy._rank_candidates(*args) == 1
    diag = policy.experiment_diagnostics()
    assert diag['rank_changed'] == diag['r06_accepted'] == 1
    assert diag['off_to_on'] == 0
    assert all(diag[k] == 0 for k in policy.INCREASE_KEYS)
    for old, current in zip(snapshots, args[:-1]):
        np.testing.assert_array_equal(old, current)


@pytest.mark.parametrize('changes', [
    {'coil': [[10., 0.], [15., 0.]], 'miss': [[.001, 0.], [.002, 0.]]},
    {'chiller': [20., 21.]},
    {'coil': [[10., 0.], [0., 1.]]},
    {'miss': [[.001, 0.], [0., .0005]]},
])
def test_rejects_tradeoff_even_when_scalar_posttrim_cost_improves(changes):
    policy, args = fixture(**changes)
    assert policy._rank_candidates(*args) == 0
    diag = policy.experiment_diagnostics()
    assert diag['rank_changed'] == 0
    assert diag['r06_unrestricted_changes'] == diag['r06_rejected_proposals'] == 1


def test_preserves_off_even_when_r05_would_start():
    policy, args = fixture(off=400.)
    assert policy._rank_candidates(*args) is None
    assert policy.experiment_diagnostics()['off_to_on'] == 0
    assert policy.experiment_diagnostics()['r06_off_kept'] == 1


def test_tie_retains_r04_row_and_reset_clears_all_counters():
    policy, args = fixture(coil=[[10., 0.], [10., 0.]])
    args[0] = np.array([800., 400.])
    args[2] = np.full((2, 2), .5)
    assert policy._rank_candidates(*args) == 1
    assert policy.experiment_diagnostics()['rank_changed'] == 0
    policy.reset()
    diag = policy.experiment_diagnostics()
    assert all(diag[k] == 0 for k in policy.GUARD_KEYS)
    assert diag['rank_evaluations'] == diag['rank_changed'] == 0


@pytest.mark.parametrize('trim', [True, False])
def test_disabled_guard_is_identical_to_r04(trim):
    meta, obs, _ = _layout([[1, 3, 4], [2, 5]], different_normalizers=True)
    base = Team3FlowPreservingPressurePolicy(meta, pressure_trim_enabled=trim)
    candidate = Team3ComponentGuardPolicy(meta, component_guard_enabled=False,
                                         pressure_trim_enabled=trim)
    for step in range(4):
        reading = obs.copy()
        reading[0] += np.float32(step*.03)
        before = reading.copy()
        _assert_same_action(candidate.get_action(reading), base.get_action(reading))
        np.testing.assert_array_equal(before, reading)


def test_single_grid_row_matches_r04_thermal_and_trim_plan():
    from test_nmindui_pressure_trim import _dispatch_args
    meta, _, _ = _layout([[1, 2, 3]])
    base = Team3FlowPreservingPressurePolicy(meta)
    candidate = Team3ComponentGuardPolicy(meta)
    for policy in (base, candidate):
        policy.grid_p.fill(800.)
        policy.grid_s.fill(305.)
        policy.grid_r.fill(.7)
    args = _dispatch_args(zone_temperature=291., rated_flow=1.7)
    expected, actual = base._dispatch(*args), candidate._dispatch(*args)
    assert expected.keys() == actual.keys()
    for key in expected:
        np.testing.assert_array_equal(actual[key], expected[key])
    assert candidate.experiment_diagnostics()['rank_changed'] == 0
