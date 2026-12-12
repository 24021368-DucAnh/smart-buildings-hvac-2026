"""R28 tests of credit isolation, causal history, reset and snapshot behavior."""

import numpy as np
import pytest

from team.research.nmindui_20261209.release_confidence import Team3ReleaseConfidencePolicy as R28
from team.research.nmindui_20261209.closing_step import Team3ClosingStepPolicy as R27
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


def test_disabled_identity():
    meta, before = sample(10)
    off, ref = R28(meta, confidence_enabled=False), R27(meta)
    for obs in (before, sample(5)[1]):
        equal_actions(off.get_action(obs), ref.get_action(obs))
    assert not off.recent_scores and not off.stats.get("guarded_steps")
