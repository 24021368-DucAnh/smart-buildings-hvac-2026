"""R24 startup, recovery and R04 isolation checks."""

import json

import numpy as np
import pytest

from team.research.nmindui_20261209.deadline_start import Team3DeadlineStartPolicy as R24
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy as R04
from team_tools import build_r04_milestone, run_nmindui_r24
from test_nmindui_pressure_trim import _layout


def morning(hour=4.5):
    meta, obs, _ = _layout([[1, 2], [3]])
    meta["observation_field_names"] += ["hod_sin_000", "hod_cos_000", "dow_sin_000", "dow_cos_000"]
    obs[:3] = [287., 288., 280.]
    obs[6:8] = 0.
    return meta, np.r_[obs, np.sin(hour*np.pi/12), np.cos(hour*np.pi/12), 0., 1.]


def equal_actions(a, b):
    for key in ("continuous_action", "discrete_action"):
        np.testing.assert_array_equal(a[key], b[key])


def test_each_ahu_has_its_own_deadline_and_only_actual_heat_reaches_observer():
    meta, obs = morning()
    p = R24(meta)
    baseline = R04(meta).get_action(obs)
    a = p.get_action(obs)
    assert p.start_steps == 15 and p.deferred == 1 and p.k == 1
    assert list(baseline["discrete_action"]) == [1, 1, 1]
    assert list(a["discrete_action"]) == [0, 1, 1]
    assert a["continuous_action"].dtype == np.float32
    assert np.all(np.abs(a["continuous_action"]) <= 1.)
    assert a["discrete_action"].dtype == np.int32
    assert len(p.applied) == 1 and not p.stats.get("guarded_steps")
    assert np.all(p.applied[-1][2][:2] == 0.) and p.applied[-1][2][-1] > 0.
    assert p.on_plans == p.stats["ahu_on_steps"] == 1
    assert p.started == {2}
    p.reset()
    assert not p.started and p.deferred == p.start_checks == p.start_steps == 0
    equal_actions(p.get_action(obs), a)


@pytest.mark.parametrize("case", ["off", "occupied", "unknown", "water", "near", "weekend", "comfort", "clock"])
def test_r04_outside_scope(case):
    meta, obs = morning(5.75 if case == "near" else 4.5)
    if case == "occupied":
        obs[7] = 1
    if case == "unknown":
        obs[7] = np.nan
    if case == "water":
        obs[5] = 305.
    if case == "weekend":
        obs[-2:] = [np.sin(10*np.pi/7), np.cos(10*np.pi/7)]
    if case == "comfort":
        obs[6] = 1
    if case == "clock":
        meta["observation_field_names"] = meta["observation_field_names"][:-4]
        obs = obs[:-4]
    p, b = R24(meta, startup_enabled=case != "off"), R04(meta)
    for _ in range(3):
        equal_actions(p.get_action(obs), b.get_action(obs))
        for field in ("mass", "load", "gain", "noise", "k"):
            np.testing.assert_equal(getattr(p, field), getattr(b, field))
    assert not p.deferred and not p.stats.get("guarded_steps")


def test_both_bands_and_capacity_infeasible_and_no_mutation():
    meta, obs = morning()
    p = R24(meta)
    p.start_steps = 15
    group = p.members[0]
    def delay(t, flow):
        return p._delay(group, t, np.zeros(2), t, 260., 332., flow)
    t = obs[:2].copy()
    # 18 total ticks minus ceil(12*(.2+.11*(293.285-287))) = 7 ticks.
    assert 0 < delay(t, np.ones(2)*2.) <= 7
    assert delay(t, np.ones(2)*.01) == 0
    assert delay(np.array([287., 299.]), np.ones(2)*2.) == 0
    np.testing.assert_array_equal(t, obs[:2])
    assert not p.applied and not p.k


def test_started_ahu_cannot_be_postponed_again_and_registration_is_scoped():
    meta, obs = morning()
    p = R24(meta)
    p.started.add(0)
    equal_actions(p.get_action(obs), R04(meta).get_action(obs))
    assert p.deferred == 0
    core = run_nmindui_r24.core
    old = core.POLICIES
    with run_nmindui_r24.configured_core():
        assert core.POLICIES == (R04.name, R24.name)
        assert core.HELPER in core.BOOTSTRAP
    assert core.POLICIES == old


def test_embedded_policy_on_active_and_occupied_steps(tmp_path):
    meta, obs = morning()
    m = build_r04_milestone.build(tmp_path/"package", policy="r24")
    nb = json.loads((tmp_path/"package"/m["notebook"]).read_text())
    scope = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec("".join(cell["source"]), scope)
    a, b = R24(meta), scope[m["selected_policy"]](meta)
    equal_actions(a.get_action(obs), b.get_action(obs))
    assert a.deferred == b.deferred == 1
    obs[6:8] = 1.
    equal_actions(a.get_action(obs), b.get_action(obs))
    assert not a.started and not b.started
