"""R31 reserve semantics, isolation and notebook. AI-assisted Team 3."""
import json

import numpy as np

from test_deadline_start import morning, equal_actions
from test_closing_step import sample
from team.research.nmindui_20261209.directional_reserve import Team3DirectionalReservePolicy as R31
from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy as R30
from team_tools import build_r04_milestone


def test_direction_and_exclusion():
    p = R31(sample(10)[0])
    c, h = p.comfort
    p.seen = np.full(3, (c+h)/2)
    low, high = np.array([c+.1, c+.1, c-1]), np.full(3, h-.1)
    p.errors = [np.array([-.25, .2, -.4])]
    lo, hi = p._reserve(low, high, p.seen)
    np.testing.assert_allclose(lo, [c+.27, c+.1, c-1])
    np.testing.assert_allclose(hi, [h-.1, h-.22, h-.1])
    p.errors *= 12
    p.margin_credit.fill(.04)
    lo, hi = p._reserve(low, high, p.seen)
    np.testing.assert_allclose(lo, [c+.27, c+.02, c-1])
    np.testing.assert_allclose(hi, [h-.02, h-.22, h-.1])
    p.errors = [np.full(3, -3.)]
    lo, hi = p._reserve(low, high, p.seen)
    np.testing.assert_allclose(lo, [c+.5, c+.5, c-1])
    p.reset()
    assert p.errors == [] and p.reserve_tightened == p.reserve_relaxed == 0


def test_disabled_matches_r30():
    meta, obs = sample(10)
    p, q = R31(meta, reserve_enabled=False), R30(meta)
    for step in [np.r_[morning()[1], 1.], obs, obs, obs, sample(5)[1]]:
        equal_actions(p.get_action(step), q.get_action(step))
    assert p.closing_steps == q.closing_steps == 1 and not p.stats.get("guarded_steps")


def test_submission(tmp_path):
    m = build_r04_milestone.build(tmp_path/"pack", policy="r31")
    nb = json.loads((tmp_path/"pack"/m["notebook"]).read_text(encoding="utf8"))
    scope = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec("".join(cell["source"]), scope)
    assert m["selected_policy"] == R31.__name__
    meta, obs = sample(10)
    p, q = R31(meta), scope[m["selected_policy"]](meta)
    for step in [np.r_[morning()[1], 1.], obs, obs, obs, sample(5)[1]]:
        equal_actions(p.get_action(step), q.get_action(step))
    assert p.closing_steps == 1 and not p.errors and not p.stats.get("guarded_steps")
    assert p.reserve_tightened > 0


def test_paired_gate_and_registry(tmp_path):
    from team_tools import run_r31_comparison as run
    from team.evaluate_nmindui_r31 import POLICY_MAP
    assert set(POLICY_MAP) == set(run.POLICIES)
    initial = run.core.POLICIES
    with run.configured():
        assert run.core.HELPER in run.core.BOOTSTRAP
        assert run.core.POLICIES == run.POLICIES
    assert initial == run.core.POLICIES
    jobs = run.jobs(tmp_path/"test")
    assert len(set((j.scenario, j.policy) for j in jobs)) == len(jobs) == 10
    rows = {s: {p: dict(loss=1 if p == run.R30 else .99, weighted_comfort_loss=0.,
                        weighted_cost_loss=0., weighted_carbon_loss=0.,
                        diagnostics=dict(reserve_relaxed=1, reserve_tightened=2))
                for p in run.POLICIES} for s in run.core.ROSTER}
    assert all(run.compare(rows)["gates"].values())
    rows[run.core.ROSTER[2]][run.R31]["weighted_comfort_loss"] = 1.1e-6
    assert run.compare(rows)["recommendation"] == "KEEP_R04"
