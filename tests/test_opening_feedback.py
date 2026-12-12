"""R26 causal feedback, inheritance and delivery checks."""
import json
from test_deadline_start import morning, equal_actions, R24, R04
from team.research.nmindui_20261209.opening_feedback import Team3OpeningFeedbackPolicy as R26
from team_tools import build_r04_milestone, run_nmindui_r26


def test_actual_deferral_then_cold_room_blocks_only_its_ahu(monkeypatch):
    meta, obs = morning()
    p = R26(meta)
    equal_actions(p.get_action(obs), R24(meta).get_action(obs))
    assert list(p.delays) == [1, 0]
    occupied = obs.copy()
    occupied[6:8] = 1
    occupied[:3] = [290., 295., 290.]
    p.seen = occupied[:3].copy()
    p._targets(occupied, p.seen, p.day_start + .25, 1)
    assert list(p.cap) == [0, -1]
    p._targets(obs, obs[:3], 4.5, 2)
    monkeypatch.setattr(R24, "_delay", lambda *args: 2)
    assert p._delay(p.members[0], None, None, None, None, None, None) == 0
    assert p.feedback_vetoes == 1
    assert p._delay(p.members[1], None, None, None, None, None, None) == 2
    assert list(p.delays) == [0, 1]
    monkeypatch.setattr(R24, "_delay", lambda *args: 0)
    assert p._delay(p.members[0], None, None, None, None, None, None) == 0
    assert p.feedback_vetoes == 1
    monkeypatch.undo()
    p.reset()
    assert list(p.cap) == [-1, -1] and not p.delays.any()
    equal_actions(p.get_action(obs), R24(meta).get_action(obs))


def test_only_occupied_opening_ticks_debit_and_recover_once():
    meta, obs = morning()
    p = R26(meta)
    p.delays[0] = 4
    obs[6] = 1
    p.seen = obs[:3].copy()
    def tick(i):
        p._targets(obs, p.seen, p.day_start + i / 12, 2)
    tick(3)
    assert p.cap[0] == -1
    obs[7] = 1
    tick(4)
    tick(5)
    assert p.cap[0] == 2
    tick(12)
    assert p.cap[0] == 2
    obs[6:8] = 0
    p._targets(obs, p.seen, 4.5, 3)
    assert not p.delays.any()
    obs[6:8] = 1
    obs[:3] = p.seen[:] = 295.
    for i in range(12):
        tick(i)
    assert p.cap[0] == 3


def test_disable_and_scope():
    meta, obs = morning()
    p = R26(meta, startup_enabled=False)
    equal_actions(p.get_action(obs), R04(meta).get_action(obs))
    old = run_nmindui_r26.core.POLICIES
    with run_nmindui_r26.configured_core():
        assert run_nmindui_r26.core.POLICIES == (R04.name, R26.name)
    assert run_nmindui_r26.core.POLICIES == old


def test_embedded_r26(tmp_path):
    meta, obs = morning()
    m = build_r04_milestone.build(tmp_path/"package", policy="r26")
    nb = json.loads((tmp_path/"package"/m["notebook"]).read_text(encoding="utf8"))
    scope = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec("".join(cell["source"]), scope)
    assert m["selected_policy"] == R26.__name__
    equal_actions(R26(meta).get_action(obs), scope[m["selected_policy"]](meta).get_action(obs))
