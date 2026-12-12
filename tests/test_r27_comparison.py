"""Same-source DEV-SMALL matrix checks."""
from itertools import product

import pytest
from team_tools import run_r27_comparison as m


def test_matrix_and_isolation(tmp_path):
    tasks = m.jobs(tmp_path/"run")
    assert len({j.directory.parent for j in tasks}) == len(tasks) == 15
    assert {(j.scenario, j.policy) for j in tasks} == set(product(m.core.ROSTER, m.POLICIES))
    assert all(j.steps == 8640 for j in tasks)
    before = m.core.POLICIES, m.core.EXTRA_SOURCE
    with m.configured():
        assert m.core.POLICIES == (m.R04, m.R20, m.R27)
        assert "team_tools/run_r27_comparison.py" in m.core.EXTRA_SOURCE
    assert before == (m.core.POLICIES, m.core.EXTRA_SOURCE)


def test_comparators_cannot_mask_regressing_case():
    rows = {(s, p): dict(loss=v, weighted_comfort_loss=0., weighted_cost_loss=v,
                         weighted_carbon_loss=0., diagnostics=dict(closing_steps=1))
            for s in m.core.ROSTER for p, v in zip(m.POLICIES, (1., .97, .98))}
    assert all(m.contrast(rows, m.R04)["gates"].values())
    assert not m.contrast(rows, m.R20)["gates"]["mean_gain"]
    bad = rows[m.core.ROSTER[-1], m.R27]
    bad.update(loss=1.001, weighted_comfort_loss=1.1e-6, diagnostics=dict(closing_steps=0))
    assert m.contrast(rows, m.R04)["gates"] == dict(mean_gain=True, loss=False,
                                                      comfort=False, activation=False)
    del rows[m.core.ROSTER[-1], m.R27]
    with pytest.raises(KeyError):
        m.contrast(rows, m.R04)
