"""R16 composition, per-call scope and notebook parity."""

import json

import numpy as np

from team.research.nmindui_20261209.recovered_economic_water import Team3RecoveredEconomicWaterPolicy
from team.research.nmindui_20261209.recovered_pulse import Team3RecoveredPulsePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout
from test_recovered_pulse import _same_action, _same_model
from test_two_step_pulse import _toy


def test_disabled_water_matches_r15_through_recovery_and_two_resets():
    meta, observation, _ = _layout([[1, 2, 3], [4, 5]], different_normalizers=True)
    base = Team3RecoveredPulsePolicy(meta)
    candidate = Team3RecoveredEconomicWaterPolicy(meta, economic_water_enabled=False)
    for _ in range(2):
        for policy in (base, candidate):
            policy.reset()
            policy.k = 246
            policy.lead_scale = 4.
            policy.empty_recovery_pending = True
        for step in range(64):
            obs = observation.copy()
            hour = (2.5 + step / 12.) % 24.
            now = 6. <= hour < 19.
            obs[base.now_col] = float(now)
            obs[base.count_col] = float(now) * 2.
            obs[base.temp_col] = 280. + .2 * step
            _same_action(base.get_action(obs), candidate.get_action(obs))
            _same_model(base, candidate)
        assert candidate.empty_recovery_preheat_steps > 0
        assert candidate.economic_water_changed_steps == 0


def test_active_reset_changes_only_water_target_and_observes_once(monkeypatch):
    meta, obs, _ = _layout([[1, 2, 3]])
    base, candidate = Team3RecoveredPulsePolicy(meta), Team3RecoveredEconomicWaterPolicy(meta)
    obs[base.temp_col] = 289.
    original_observation = obs.copy()
    observe = candidate._observe
    calls = []
    def counted(reading):
        calls.append(1)
        return observe(reading)
    monkeypatch.setattr(candidate, "_observe", counted)
    for _ in range(12):
        a, b = base.get_action(obs), candidate.get_action(obs)
        slot = candidate.water_slot[0]
        assert b["continuous_action"][slot] >= a["continuous_action"][slot]
        comparable = {key: value.copy() for key, value in b.items()}
        comparable["continuous_action"][slot] = a["continuous_action"][slot]
        _same_action(a, comparable)
        _same_model(base, candidate)
    assert candidate.economic_water_changed_steps > 0
    assert len(calls) == candidate.k == 12
    np.testing.assert_array_equal(obs, original_observation)


def test_recovery_and_pulse_lifecycle_remain_available_with_water_layer():
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = Team3RecoveredEconomicWaterPolicy(meta)
    policy.gain[:] = .002
    policy.coupling[:] = 10.
    policy.empty_recovery_pending = True
    policy.lead_scale = 4.
    obs[policy.now_col] = 0.
    obs[policy.count_col] = 0.
    assert policy._targets(obs, np.full(3, 280.), 2.5, 0)[3]
    assert policy.empty_recovery_preheat_steps == 1
    obs[policy.now_col] = 1.
    obs[policy.count_col] = 1.
    policy._targets(obs, np.full(3, 295.), 12., 0)
    _, args, _ = _toy()
    policy._dispatch(*args)
    assert policy.pulse_selected_plans == 1
    diagnostics = policy.experiment_diagnostics()
    assert diagnostics["pulse_selected_plans"] == diagnostics["empty_recovery_preheat_steps"] == 1
    assert "economic_water_changed_steps" in diagnostics
    policy.reset()
    assert policy.economic_water_changed_steps == policy.pulse_selected_plans == policy.empty_recovery_preheat_steps == 0


def test_embedded_and_local_water_composition_match_while_reset_active(tmp_path):
    manifest = builder.build(tmp_path / "package", policy="r16")
    notebook = json.loads((tmp_path / "package" / manifest["notebook"]).read_text())
    scope = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec(compile("".join(cell["source"]), cell["id"], "exec"), scope)
    meta, obs, _ = _layout([[1, 2, 3]])
    local = Team3RecoveredEconomicWaterPolicy(meta)
    embedded = scope["Team3RecoveredEconomicWaterPolicy"](meta)
    obs[local.temp_col] = 289.
    for _ in range(12):
        _same_action(local.get_action(obs), embedded.get_action(obs))
        _same_model(local, embedded)
    assert local.economic_water_changed_steps == embedded.economic_water_changed_steps > 0
    assert manifest["dev_small_reference"] == {"status": "NOT_RUN", "comparison": "R15/R16"}
    assert manifest["kaggle_score"] is None
