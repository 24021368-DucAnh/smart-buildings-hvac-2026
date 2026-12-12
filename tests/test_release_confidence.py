"""R28 tests of credit isolation, causal history, reset and snapshot behavior."""
import json

import numpy as np
import pytest

from team.research.nmindui_20261209.release_confidence import Team3ReleaseConfidencePolicy as R28
from team.research.nmindui_20261209.closing_step import Team3ClosingStepPolicy as R27
from team_tools import build_r04_milestone, run_nmindui_r28
from test_closing_step import sample, equal_actions


@pytest.mark.parametrize("noise,blocked", [(.59, True), (.05, False)])
def test_release_mask_does_not_mutate_credits(noise, blocked, monkeypatch):
    meta, obs = sample(10)
    p = R28(meta)
    p.seen = np.full(3, 295.)
    p.leaving = True
    p.recent_scores = [np.array([noise, .01, .01])] * 4

    def release(self, obs):
        self.released[:2] = True
        self.departures[:2] = 2

    monkeypatch.setattr(R27, "_sense", release)
    monkeypatch.setattr(p, "_departure_scores", lambda: np.array([.804, .9, .2]))
    p._sense(obs)
    low = p._targets(obs, p.seen, 17., 1)[0]
    assert bool(low[0] >= p.comfort[0]) == blocked
    assert low[1] < p.comfort[0]
    assert list(p.released) == [True, True, False]
    assert list(p.departures) == [2, 2, 0]
    assert p.blocked_releases == int(blocked)
    p._sense(obs)
    assert p.blocked_releases == int(blocked)
    monkeypatch.setattr(R27, "_sense", lambda self, obs: self.released.fill(False))
    p._sense(obs)
    assert not p.unconfirmed.any()
    p.reset()
    assert not p.recent_scores and not p.protected_zone_steps


def test_disabled_and_packaging(tmp_path):
    meta, before = sample(10)
    off, ref = R28(meta, confidence_enabled=False), R27(meta)
    m = build_r04_milestone.build(tmp_path/"pack", policy="r28")
    nb = json.loads((tmp_path/"pack"/m["notebook"]).read_text(encoding="utf8"))
    scope = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec("".join(cell["source"]), scope)
    assert m["selected_policy"] == R28.__name__
    p, embedded = R28(meta), scope[m["selected_policy"]](meta)
    for obs in (before, sample(5)[1]):
        equal_actions(off.get_action(obs), ref.get_action(obs))
        equal_actions(p.get_action(obs), embedded.get_action(obs))
    assert not off.recent_scores and not p.stats.get("guarded_steps")
    assert run_nmindui_r28.POLICIES == (R27.name, R28.name)
