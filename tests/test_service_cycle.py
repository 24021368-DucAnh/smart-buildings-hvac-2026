import json

import numpy as np
import pytest

from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy as R20
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy as Recovery
from team.research.nmindui_20261209.closing_step import Team3ClosingStepPolicy as Closing
from team.research.nmindui_20261209.service_cycle import Team3ServiceCyclePolicy as Cycle
from team_tools import build_r04_milestone, run_nmindui_r24
from test_deadline_start import morning, equal_actions


def sample(hour, occupied):
    meta, obs = morning(hour)
    meta["evening_start_hour"] = 19
    meta["observation_field_names"].append("comfort_mode_soon")
    obs[6:8] = occupied
    return meta, np.r_[obs, 0.].astype(np.float32)


@pytest.mark.parametrize("start,close,parent", [(False, False, R20), (True, False, Recovery),
                                                 (False, True, Closing)])
def test_single_mechanisms_preserve_parent(start, close, parent):
    meta, am = sample(4.5, False)
    p = Cycle(meta, startup_enabled=start, closing_enabled=close)
    ref = parent(meta)
    for _ in range(2):
        for obs in (am, sample(18+50/60, True)[1], sample(18+55/60, True)[1]):
            equal_actions(p.get_action(obs), ref.get_action(obs))
            for attr in ("mass", "gain", "load", "margin_credit", "k"):
                np.testing.assert_array_equal(getattr(p, attr), getattr(ref, attr))
            assert not p.stats.get("guarded_steps")
        p.reset()
        ref.reset()
        assert not p.closing_steps and not p.deferred


def test_packaged_day_and_night(tmp_path):
    with run_nmindui_r24.configured_core(cycle=True):
        assert run_nmindui_r24.core.POLICIES == (Recovery.name, Cycle.name)
    dest = tmp_path/"cycle"
    manifest = build_r04_milestone.build(dest, policy="r28c")
    scope = {}
    for cell in json.loads((dest/manifest["notebook"]).read_bytes())["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec("".join(cell["source"]), scope)
    meta, am = sample(4.5, False)
    p, embedded = Cycle(meta), scope[manifest["selected_policy"]](meta)
    equal_actions(p.get_action(am), embedded.get_action(am))
    assert p.deferred == 1
    p.reset()
    embedded.reset()
    for hour in (18+50/60, 18+55/60):
        obs = sample(hour, True)[1]
        action = p.get_action(obs)
        equal_actions(action, embedded.get_action(obs))
    assert not action["discrete_action"].any()
    assert not p.applied[-1][0].any() and not p.applied[-1][2].any()
    assert p.experiment_diagnostics()["closing_steps"] == embedded.closing_steps == 1
    assert p.k == 2 and not p.stats.get("guarded_steps")


def test_local_trace_preserves_actions_and_estimator():
    from team.evaluate_nmindui_r24 import _CycleTrace, diagnostics

    meta, am = sample(4.5, False)
    observer, ref = _CycleTrace(meta), Cycle(meta)
    try:
        for i, obs in enumerate((am, sample(18+50/60, True)[1], sample(18+55/60, True)[1])):
            equal_actions(observer.get_action(obs), ref.get_action(obs))
            assert observer.k == ref.k == len(observer.events) == i+1
            np.testing.assert_array_equal(observer.innovation, ref.innovation)
            np.testing.assert_array_equal(observer.departures, ref.departures)
        np.testing.assert_allclose(observer.events[-1][1], ref.innovation/ref.sensitivity)
        assert not observer.stats.get("guarded_steps")
        observer.reset()
        assert not observer.events
    finally:
        diagnostics._instances.remove(observer)
