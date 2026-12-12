"""R27 timing and composition, AI-assisted."""
import json
import numpy as np
import pytest

from test_deadline_start import morning, equal_actions
from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy as R20
from team.research.nmindui_20261209.closing_step import Team3ClosingStepPolicy as R27
from team_tools import build_r04_milestone, run_nmindui_r27


def sample(minute, end=19):
    meta, obs = morning(end - minute/60)
    meta["evening_start_hour"] = end
    meta["observation_field_names"].append("comfort_mode_soon")
    obs[6:8] = 1
    return meta, np.r_[obs, 0.].astype(np.float32)


@pytest.mark.parametrize("end", [17, 19, 21])
def test_one_tick_only_including_pump(end):
    meta, before = sample(10, end)
    p, ref = R27(meta), R20(meta)
    equal_actions(p.get_action(before), ref.get_action(before))
    last = sample(5, end)[1]
    action = p.get_action(last)
    assert ref.get_action(last)["discrete_action"].any()
    assert not action["discrete_action"].any()
    assert not p.applied[-1][0].any() and not p.applied[-1][2].any()
    assert p.closing_steps == 1 and not p.stats.get("guarded_steps")
    p.reset()
    assert p.closing_steps == 0
    equal_actions(p.get_action(last), R20(meta).get_action(last))


@pytest.mark.parametrize("case", ["gap", "soon", "disabled", "no_end", "bad_clock", "no_soon"])
def test_timing_fallback(case):
    meta, before = sample(15 if case == "gap" else 10)
    last = sample(5)[1]
    if case == "soon":
        last[-1] = 1.
    if case == "no_end":
        del meta["evening_start_hour"]
    if case == "bad_clock":
        last[-5:-3] *= .25
    if case == "no_soon":
        meta["observation_field_names"].pop()
        before, last = before[:-1], last[:-1]
    p, ref = R27(meta, closing_enabled=case != "disabled"), R20(meta)
    for obs in (before, last):
        equal_actions(p.get_action(obs), ref.get_action(obs))
    assert not p.closing_steps and not p.stats.get("guarded_steps")


def test_package_and_parent(tmp_path):
    with run_nmindui_r27.configured_core():
        assert run_nmindui_r27.core.POLICIES == (R20.name, R27.name)
    m = build_r04_milestone.build(tmp_path/"pack", policy="r27")
    nb = json.loads((tmp_path/"pack"/m["notebook"]).read_text(encoding="utf8"))
    scope = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec("".join(cell["source"]), scope)
    meta, before = sample(10)
    a, b = R27(meta), scope[m["selected_policy"]](meta)
    for obs in (before, sample(5)[1]):
        equal_actions(a.get_action(obs), b.get_action(obs))
    assert a.closing_steps == b.closing_steps == 1
