import itertools
import json

import numpy as np
import pytest

from team.research.nmindui_20261209.departure_assignment import (
    Team3DepartureAssignmentPolicy, departure_credit,
)
from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy
from team_tools import build_r04_milestone, run_nmindui_r20
from test_nmindui_pressure_trim import _layout


@pytest.mark.parametrize("signal, moved, expected", [
    ([2., .98, 0.], 3, [2, 1, 0]),
    ([1., .86, .84], 2, [0, 0, 0]),
    ([1., .64, .64], 2, [1, 0, 0]),
    ([1., .1, 0.], 2, [0, 0, 0]),
    ([1., np.nan, 0.], 1, [0, 0, 0]),
    ([1., 0., 0.], 7, [0, 0, 0]),
])
def test_confidence_and_abstention(signal, moved, expected):
    result = departure_credit(np.array(signal), np.full(3, 2), moved, .1)
    np.testing.assert_array_equal(result, expected)


def test_credit_is_a_lower_bound_across_near_optimal_allocations():
    rng = np.random.default_rng(25)
    for _ in range(100):
        remaining = rng.integers(0, 3, 5)
        signal = rng.uniform(-.3, 2, 5)
        moved = int(rng.integers(1, 5))
        credit = departure_credit(signal, remaining, moved, .1)
        choices = np.array([x for x in itertools.product(*(range(n+1) for n in remaining))
                            if sum(x) == moved])
        if not len(choices):
            assert not credit.any()
            continue
        loss = np.sum((choices-signal)**2, axis=1)
        assert np.all(credit <= choices[loss <= loss.min()+.4])


def test_partial_assignment_and_reset():
    meta, obs, _ = _layout([list(range(1, 10))])
    p = Team3DepartureAssignmentPolicy(meta)
    p.peak = p.count_2 = 9
    p.count_1 = obs[p.count_col] = 7
    p.samples = [1.] * p.OCC_MIN_SAMPLES
    p.sensitivity = np.ones(9)/p.PERSON_W
    p.innovation = -np.array([1., .64, .64, 0., 0., 0., 0., 0., 0.])
    p._sense(obs)
    assert p.released.tolist() == [True] + [False]*8
    assert p.assignment_credits == p.assignment_releases == 1
    p._sense(obs)
    assert p.assignment_credits == 1
    p.reset()
    assert not p.released.any() and p.assignment_credits == 0


def test_assignment_pair_and_notebook_parity(tmp_path):
    core = run_nmindui_r20.core
    with run_nmindui_r20.configured_core(assignment=True):
        assert core.POLICIES == (Team3EarnedMarginPolicy.name, Team3DepartureAssignmentPolicy.name)
    with run_nmindui_r20.configured_core():
        assert core.POLICIES == run_nmindui_r20.POLICIES
    out = tmp_path/'m45'
    m = build_r04_milestone.build(out, policy='r25')
    scope = {}
    for cell in json.loads((out/m['notebook']).read_bytes())['cells']:
        if cell['cell_type'] == 'code':
            code = compile(''.join(cell['source']), cell['id'], 'exec')
            if cell['id'] not in ('bootstrap', 'official-server'):
                exec(code, scope)
    meta, obs, _ = _layout([[1, 2, 3], [4, 5]])
    a = Team3EarnedMarginPolicy(meta)
    b = Team3DepartureAssignmentPolicy(meta, assignment_enabled=False)
    c = Team3DepartureAssignmentPolicy(meta)
    d = scope[m['selected_policy']](meta)
    for _ in range(2):
        for p in (a, b, c, d):
            p.reset()
        for count in [5]*18+[4, 4, 2, 2, 0, 0]:
            obs[c.count_col] = count
            for left, right in [(a, b), (c, d)]:
                x, y = left.get_action(obs), right.get_action(obs)
                assert all(x[k].tobytes() == y[k].tobytes() for k in x)
                assert not left.stats.get('guarded_steps') and not right.stats.get('guarded_steps')
