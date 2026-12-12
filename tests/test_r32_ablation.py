"""Team 3 R32 factorial checks, AI-assisted."""
import json

import numpy as np
import pytest

from test_closing_step import sample
from test_deadline_start import equal_actions, morning
from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy as Base
from team.research.nmindui_20261209.directional_reserve import Team3DirectionalReservePolicy as Both
from team.research.nmindui_20261209.reserve_ablation import (
    Team3RelaxOnlyPolicy as Relax, Team3TightenOnlyPolicy as Tighten,
)
from team_tools import build_r04_milestone


def test_decomposition_including_mixed_zone_and_released_zone():
    policies = [cls(sample(10)[0]) for cls in (Both, Relax, Tighten)]
    c, h = policies[0].comfort
    low, high = np.array([c+.1, c+.1, c-1]), np.full(3, h-.1)
    def bounds(p):
        p.seen = np.full(3, (c+h)/2)
        p.errors = [np.array([-.25, .2, -.4])] * 12
        p.margin_credit.fill(.04)
        return p._reserve(low, high, p.seen)
    (bl, bh), (rl, rh), (tl, th) = map(bounds, policies)
    assert np.all(rl <= low) and np.all(rh >= high)
    assert np.all(tl >= low) and np.all(th <= high)
    np.testing.assert_allclose(bl, rl + tl - low)
    np.testing.assert_allclose(bh, rh + th - high)
    assert rl[2] == tl[2] == low[2] and rh[2] == th[2] == high[2]
    assert policies[1].reserve_tightened == policies[2].reserve_relaxed == 0
    assert policies[1].reserve_relaxed == policies[2].reserve_tightened == 2


@pytest.mark.parametrize("name,cls", [("r32", Relax), ("r32t", Tighten)])
def test_payload_and_disabled_identity(name, cls, tmp_path):
    m = build_r04_milestone.build(tmp_path/"pack", policy=name)
    nb = json.loads((tmp_path/"pack"/m["notebook"]).read_text(encoding="utf8"))
    scope = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec("".join(cell["source"]), scope)
    assert m["selected_policy"] == cls.__name__
    meta, obs = sample(10)
    p, q = cls(meta), scope[m["selected_policy"]](meta)
    base, disabled = Base(meta), cls(meta, reserve_enabled=False)
    for step in [np.r_[morning()[1], 1.], obs, obs, obs, sample(5)[1]]:
        equal_actions(p.get_action(step), q.get_action(step))
        equal_actions(disabled.get_action(step), base.get_action(step))
    for policy in (p, q, base, disabled):
        assert policy.closing_steps == 1 and not policy.stats.get("guarded_steps")
        policy.reset()
        assert policy.closing_steps == 0


def test_factorial_matrix_and_sign(tmp_path):
    from team_tools import run_r32_comparison as r
    from team.evaluate_nmindui_r32 import POLICY_MAP
    assert set(POLICY_MAP) == set(r.POLICIES)
    assert len({(j.policy, j.scenario) for j in r.jobs(tmp_path/"pair")}) == 20
    with r.configured():
        assert r.core.HELPER in r.core.BOOTSTRAP
    rows = {s: {p: dict(loss=loss, weighted_comfort_loss=0., weighted_cost_loss=loss,
                        weighted_carbon_loss=0., diagnostics=dict(
                            reserve_relaxed=int(p==r.R32), reserve_tightened=int(p==r.R32T)))
                for p, loss in zip(r.POLICIES, (1., .99, .98, 1.02))}
            for s in r.core.ROSTER}
    result = r.compare(rows)
    assert result["review"] == [r.R32]
    assert result["interaction"][r.core.ROSTER[0]]["loss"] == pytest.approx(-.01)
    rows[r.core.ROSTER[3]][r.R32]["weighted_comfort_loss"] = 2e-6
    assert not r.compare(rows)["review"]
