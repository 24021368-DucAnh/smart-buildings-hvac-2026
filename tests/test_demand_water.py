"""R07 capacity, state and embedded-source regressions."""

import json

import numpy as np

from team.research.nmindui_20261209.demand_water import Team3DemandWaterPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout


def test_disabled_reset_matches_r04_actions_and_model_state():
    meta, obs, _ = _layout([[1, 2, 3], [4, 5]])
    original = obs.copy()
    base = Team3FlowPreservingPressurePolicy(meta)
    candidate = Team3DemandWaterPolicy(meta, water_reset_enabled=False)
    for _ in range(2):
        base.reset()
        candidate.reset()
        for _ in range(8):
            a, b = base.get_action(obs), candidate.get_action(obs)
            for key in a:
                np.testing.assert_array_equal(a[key], b[key])
            np.testing.assert_array_equal(base.gain, candidate.gain)
            assert base.k == candidate.k
    np.testing.assert_array_equal(obs, original)
    assert candidate.stats.get("guarded_steps", 0) == 0


def test_unclipped_heating_duty_can_request_hotter_water():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3DemandWaterPolicy(meta)
    obs[candidate.temp_col] = 285.
    obs[candidate.water_col] = 310.
    action = candidate.get_action(obs)
    assert candidate.required_water_temperature > 310.
    assert 310. <= candidate.water_target <= 350.
    assert candidate.stats.get("guarded_steps", 0) == 0
    assert np.isfinite(action["continuous_action"]).all()
    assert (np.abs(action["continuous_action"]) <= 1.).all()


def test_idle_water_resets_without_charging_and_is_resettable():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3DemandWaterPolicy(meta)
    obs[candidate.temp_col] = 295.
    obs[candidate.count_col] = 0.
    obs[candidate.now_col] = 0.
    candidate.get_action(obs)
    assert candidate.water_target == 310.
    candidate.reset()
    assert candidate.water_target == 332.
    assert candidate.water_reset_steps == 0
    assert candidate.last_action is None


def test_notebook_embeds_the_runtime_policy(tmp_path):
    manifest = builder.build(tmp_path / "package", policy="r07")
    notebook = json.loads((tmp_path / "package" / manifest["notebook"]).read_bytes())
    scope = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec(compile("".join(cell["source"]), cell["id"], "exec"), scope)
    meta, obs, _ = _layout([[1, 2, 3]])
    local, embedded = Team3DemandWaterPolicy(meta), scope["Team3DemandWaterPolicy"](meta)
    for _ in range(8):
        a, b = local.get_action(obs), embedded.get_action(obs)
        for key in a:
            np.testing.assert_array_equal(a[key], b[key])
    assert manifest["selected_policy"] == "Team3DemandWaterPolicy"
    assert manifest["dev_small_reference"]["status"] == "NOT_RUN"


def test_impossible_discharge_duty_does_not_force_maximum_water(monkeypatch):
    meta, _, _ = _layout([[1, 2, 3]])
    candidate = Team3DemandWaterPolicy(meta)
    conductance = np.full(3, 500.)
    supply = np.full(3, 290.)
    plan = {"run": 1, "conductance": conductance, "supply": supply}
    monkeypatch.setattr(Team3FlowPreservingPressurePolicy, "_dispatch", lambda *args: plan)
    group = np.arange(3)
    candidate._dispatch(group, np.full(3, 290.), np.full(3, 294.), np.full(3, 297.),
                        np.full(3, -100000.), np.full(3, 290.), 260., 310., np.full(3, 2.), True)
    duty = 500. * (308.15 - 290.)
    expected = 290. + duty * np.sqrt(1.03) / (candidate.COIL_WK * np.sqrt(9.)) + .5
    np.testing.assert_allclose(candidate.required_water_temperature, expected)
    assert candidate.required_water_temperature < 350.
    assert candidate.water_discharge_limited_plans == 1


def test_active_heating_target_decreases_gradually(monkeypatch):
    meta, _, _ = _layout([[1, 2, 3]])
    candidate = Team3DemandWaterPolicy(meta)
    candidate.water_target = 350.

    def heating_action(self, obs):
        self.required_water_temperature = 320.
        self.water_heat_requested = True
        return {"continuous_action": np.zeros(self.n_continuous, dtype=np.float32),
                "discrete_action": np.ones(self.n_discrete, dtype=np.int32)}

    monkeypatch.setattr(Team3FlowPreservingPressurePolicy, "_decide", heating_action)
    candidate._decide(None)
    assert candidate.water_target == 349.5
