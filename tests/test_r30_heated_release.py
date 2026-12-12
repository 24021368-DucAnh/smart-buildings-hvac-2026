"""R30 composition, heating qualification and source packaging."""
import json

import numpy as np
import pytest

from test_deadline_start import morning, equal_actions
from test_closing_step import sample
from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy as R30
from team.research.nmindui_20261209.service_cycle import Team3ServiceCyclePolicy as Cycle
from team_tools import build_r04_milestone


def test_disabled_identity_and_reset():
    meta, obs = sample(10)
    p, ref = R30(meta, confidence_enabled=False), Cycle(meta)
    for _ in range(2):
        for step in (np.r_[morning()[1], 1.], obs, sample(5)[1]):
            equal_actions(p.get_action(step), ref.get_action(step))
            for key in ("mass", "load", "gain", "released", "departures"):
                np.testing.assert_array_equal(getattr(p, key), getattr(ref, key))
        assert p.closing_steps == ref.closing_steps == 1
        assert p.deferred == ref.deferred and not p.stats.get("guarded_steps")
        p.reset()
        ref.reset()


@pytest.mark.parametrize("heat,expected", [
    ([2000.] * 4, True), ([1.]*4, False), ([2000., 0., 2000., 2000.], False),
    ([2000.]*3, False), ([np.nan]*4, False)])
def test_heating_only_on_new_release(heat, expected, monkeypatch):
    meta, obs = sample(10)
    p = R30(meta)
    p.recent_scores = [np.full(3, .6)] * 4
    p.applied = [(None, None, np.array([v, 0., v])) for v in heat]
    monkeypatch.setattr(Cycle, "_sense", lambda self, obs: self.released.fill(True))
    monkeypatch.setattr(p, "_departure_scores", lambda: np.array([.8, .8, 1.3]))
    p._sense(obs)
    assert list(p.unconfirmed) == [expected, False, False]
    assert p.blocked_releases == int(expected)
    p.applied = []
    p._sense(obs)
    assert list(p.unconfirmed) == [expected, False, False]
    assert p.released.all()
    p.reset()
    assert not p.unconfirmed.any() and p.blocked_releases == 0


def test_payload(tmp_path):
    m = build_r04_milestone.build(tmp_path/"pack", policy="r30")
    nb = json.loads((tmp_path/"pack"/m["notebook"]).read_text(encoding="utf8"))
    scope = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec("".join(cell["source"]), scope)
    assert m["selected_policy"] == R30.__name__
    meta, obs = sample(10)
    p, q = R30(meta), scope[m["selected_policy"]](meta)
    for step in (np.r_[morning()[1], 1.], obs, sample(5)[1]):
        equal_actions(p.get_action(step), q.get_action(step))
    assert not p.stats.get("guarded_steps") and p.closing_steps == 1


def test_full_matrix_and_denver_gate(tmp_path):
    from team_tools import run_r30_comparison as run
    from team.evaluate_nmindui_r30 import POLICY_MAP
    assert set(run.POLICIES) == set(POLICY_MAP)
    original = run.core.HELPER
    with run.configured():
        assert run.core.HELPER in run.core.BOOTSTRAP
        assert run.core.POLICIES == run.POLICIES
        assert run.core.CANDIDATE == R30.name
    assert run.core.HELPER == original
    tasks = run.jobs(tmp_path/"run")
    assert len({(j.scenario,j.policy) for j in tasks}) == len(tasks) == 25
    rows = {(j.scenario,j.policy): dict(loss=.99 if j.policy == run.R30 else 1.,
                                        weighted_comfort_loss=0., weighted_carbon_loss=0.,
                                        weighted_cost_loss=1., diagnostics=dict(protected_zone_steps=1))
            for j in tasks}
    def verdict():
        return run.decision([run.contrast(rows, b) for b in run.POLICIES[:-1]])
    assert verdict() == "ELIGIBLE_FOR_REVIEW"
    rows[run.core.ROSTER[1], run.R30]["weighted_comfort_loss"] = 2e-6
    assert verdict() == "KEEP_R04"
