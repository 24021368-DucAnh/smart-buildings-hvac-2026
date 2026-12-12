import json

import numpy as np
import pytest

from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy as R20
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy as R26
from team_tools import build_r04_milestone, run_nmindui_r24
from test_deadline_start import morning, equal_actions


def test_split_preheat_and_ahu_deferral_feed_one_observer():
    meta, obs = morning()
    obs[:3] = [278., 292., 291.]
    policy = R26(meta)
    action = policy.get_action(obs)
    assert policy.split_calls == policy.deferred == 1
    assert list(action["discrete_action"]) == [1, 0, 1]
    assert policy.k == len(policy.applied) == 1
    heat = policy.applied[0][2]
    assert heat[0] > 1. and heat[1] == heat[2] == 0.
    assert policy.on_plans == 1 and not policy.stats.get("guarded_steps")
    policy.reset()
    assert policy.zone_holds == policy.split_calls == policy.deferred == 0
    equal_actions(action, policy.get_action(obs))


@pytest.mark.parametrize("case", ["disabled", "occupied", "missing", "water", "sensor", "comfort", "near"])
def test_r20_fallback(case):
    meta, obs = morning(5.75 if case == "near" else 4.5)
    if case in ("occupied", "missing"):
        obs[7] = 1. if case == "occupied" else np.nan
    if case == "water":
        obs[5] = 302.
    if case == "sensor":
        obs[1] = np.nan
    if case == "comfort":
        obs[6] = 1.
    a, b = R20(meta), R26(meta, startup_enabled=case != "disabled")
    for _ in range(3):
        equal_actions(a.get_action(obs), b.get_action(obs))
        for key in ("noise", "gain", "mass", "load", "k", "margin_credit"):
            np.testing.assert_array_equal(getattr(a, key), getattr(b, key))
    assert not b.stats.get("guarded_steps") and not b.split_calls and not b.deferred


def test_forecast_extends_through_recovery_without_observer_writes(monkeypatch):
    meta, obs = morning()
    p = R26(meta)
    p.start_steps = 15
    group = p.members[0]
    calls = []
    stage = p._stage
    def record(*args):
        calls.append(args[3].copy())
        return stage(*args)
    monkeypatch.setattr(p, "_stage", record)
    temp = obs[:2].copy()
    low = temp + (p.comfort[0]+.135-temp)/15
    args = (group, temp, low, np.full(2, 297.), np.zeros(2), temp, 260., 332., np.full(2, 2.))
    base = p._base_plan(*args, True)
    schedule = p._schedule(*args, base)
    assert schedule is not None and not schedule[1]["run"]
    assert len(calls) == 18 + 36 - 1
    assert np.all(calls[0][-1] < calls[0][0])
    np.testing.assert_allclose(calls[17][0]-calls[16][0], p.mode_step[group])
    np.testing.assert_array_equal(temp, obs[:2])
    assert not p.k and not p.applied and p.mass is None


def test_registered_pair_and_notebook_actions(tmp_path):
    with run_nmindui_r24.configured_core(recovery=True):
        assert run_nmindui_r24.core.POLICIES == (R20.name, R26.name)
    dest = tmp_path/"m46"
    m = build_r04_milestone.build(dest, policy="r26")
    nb = json.loads((dest/m["notebook"]).read_text())
    scope = {}
    for c in nb["cells"]:
        if c["cell_type"] == "code":
            code = compile("".join(c["source"]), c["id"], "exec")
            if c["id"] not in ("bootstrap", "official-server"):
                exec(code, scope)
    meta, obs = morning()
    obs[:3] = [278., 292., 291.]
    p, embedded = R26(meta), scope[m["selected_policy"]](meta)
    equal_actions(p.get_action(obs), embedded.get_action(obs))
    assert p.split_calls == embedded.split_calls == 1
    obs[6:8] = 1.
    obs[:3] = 295.
    obs[-4:-2] = [np.sin(8*np.pi/12), np.cos(8*np.pi/12)]
    for _ in range(10):
        equal_actions(p.get_action(obs), embedded.get_action(obs))
    assert p.margin_relax_steps > 0
    assert not p.stats.get("guarded_steps")


@pytest.mark.parametrize("watts", [.5, 1., 1.5])
@pytest.mark.parametrize("other_on", [False, True])
def test_first_step_pump_cutoff_does_not_mutate_command(monkeypatch, watts, other_on):
    meta, obs = morning()
    p = R26(meta)
    p.start_steps = 15
    t = obs[:2]
    args = (p.members[0], t, t+.5, np.full(2, 297.), np.zeros(2), t, 260., 332., np.full(2, 2.))
    base = p._base_plan(*args, True)
    base["coil"][:] = [watts, 0.]
    monkeypatch.setattr(p, "_other_pump", lambda *_: (0., 0., other_on))
    for method in ("_energy", "_predict"):
        original = getattr(p, method)
        observed = []
        def capture(*a, **kw):
            plan = a[0] if method == "_energy" else a[4]
            observed.append(plan["coil"].copy())
            return original(*a, **kw)
        with monkeypatch.context() as patch:
            patch.setattr(p, method, capture)
            p._schedule(*args, base)
        rows = observed[0]
        expected = watts if other_on or watts > 1. else 0.
        assert rows[0, 0] == rows[len(rows)//2, 0] == expected
        assert base["coil"][0] == watts
