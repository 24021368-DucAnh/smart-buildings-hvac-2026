import json

import numpy as np
import pytest

from team.research.nmindui_20261209.capacity_envelope import Team3CapacityPolicy as R29, delayed_ceiling
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy as R26
from team_tools import build_r04_milestone, run_nmindui_r24
from test_deadline_start import morning, equal_actions


def test_delayed_heating_matches_inherited_predictor():
    meta, _ = morning()
    p = R29(meta)
    group = p.members[0]
    air, slab = np.array([272., 289.]), np.array([270., 288.])
    load = np.array([-1000., -250.])
    full = np.array([1180., 1550.])
    expected = delayed_ceiling(air, slab, p.gain[group], p.coupling[group], load, full,
                               p.DISCHARGE_LIMIT, p.MASS_RATE, 48)
    for step in range(48):
        plan = {"conductance": full if step else np.zeros(2),
                "supply": np.full(2, p.DISCHARGE_LIMIT), "coil": np.zeros(2)}
        air = p._predict(group, air, slab, load, plan)
        slab = slab + p.MASS_RATE*(air-slab)
    np.testing.assert_allclose(expected, air, rtol=1e-13)


def deep_cold():
    meta, obs = morning(2.)
    obs[:5] = [265., 290., 288., 245., 245.]
    return meta, obs


def prepare(p):
    p.coupling[0] = 2800.
    p.gain[0] = .00024
    p.empty_ticks = 287


@pytest.mark.parametrize("case", ["short", "count", "disabled", "water", "sensor", "weather", "flow", "now"])
def test_fallback_reproduces_recovery_mpc(case):
    meta, obs = deep_cold()
    p, ref = R29(meta, capacity_enabled=case != "disabled"), R26(meta)
    prepare(p)
    prepare(ref)
    if case == "short":
        p.empty_ticks -= 1
    if case in ("count", "now"):
        obs[7 if case == "count" else 6] = 1.
    if case in ("sensor", "weather", "flow", "water"):
        obs[{"sensor": 0, "weather": 3, "flow": 8, "water": 5}[case]] = np.nan
    equal_actions(p.get_action(obs), ref.get_action(obs))
    assert p.capacity_calls == 0 and not p.stats.get("guarded_steps")


def test_packaged_urgent_room_starts_one_ahu_and_pump(tmp_path):
    with run_nmindui_r24.configured_core(capacity=True):
        assert run_nmindui_r24.core.POLICIES == (R26.name, R29.name)
    dest = tmp_path/"m49"
    m = build_r04_milestone.build(dest, policy="r29c")
    scope = {}
    for cell in json.loads((dest/m["notebook"]).read_bytes())["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec("".join(cell["source"]), scope)
    meta, obs = deep_cold()
    p, embedded = R29(meta), scope[m["selected_policy"]](meta)
    prepare(p)
    prepare(embedded)
    action = p.get_action(obs)
    equal_actions(action, embedded.get_action(obs))
    assert not R26(meta).get_action(obs)["discrete_action"].any()
    assert list(action["discrete_action"]) == [1, 0, 1]
    assert p.k == len(p.applied) == p.early_calls == p.capacity_rooms == 1
    assert p.applied[-1][2][0] > 0 and not p.stats.get("guarded_steps")
    p.reset()
    assert p.early_calls == p.deadline == p.empty_ticks == 0


def test_shared_ahu_neighbour_does_not_pay_for_early_heat():
    meta, obs = deep_cold()
    p = R29(meta)
    prepare(p)
    p.get_action(obs)
    assert p.early_calls == 1 and p.capacity_rooms == 1
    state = p._step_model(p.seen, p.applied[-1], p.load)
    passive = (p.seen + p.gain*(p.coupling*p.mass+p.load))/(1.+p.gain*p.coupling)
    assert state[1] >= passive[1]-1e-7


def test_infeasible_neighbour_compensation_keeps_ahu_off(monkeypatch):
    meta, obs = deep_cold()
    p = R29(meta)
    prepare(p)
    original = p._base_plan

    def no_reheat_next_door(*args):
        plan = original(*args)
        if plan["run"] and len(plan["coil"]) == 2:
            plan["coil"][1] = 0.
        return plan

    monkeypatch.setattr(p, "_base_plan", no_reheat_next_door)
    equal_actions(p.get_action(obs), R26(meta).get_action(obs))
    assert p.capacity_checks and not p.capacity_calls and not p.stats.get("guarded_steps")
