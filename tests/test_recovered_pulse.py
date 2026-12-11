"""R15 feature ablations, cooperative lifecycle and notebook parity."""

import json

import numpy as np
import pytest

from team.research.nmindui_20261209.empty_confirm import Team3AdaptiveEmptyConfirmPolicy
from team.research.nmindui_20261209.empty_recovery import Team3EmptyRecoveryPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.recovered_pulse import Team3RecoveredPulsePolicy
from team.research.nmindui_20261209.two_step_pulse import Team3TwoStepPulsePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout
from test_two_step_pulse import _toy


def _same_action(first, second):
    assert first.keys() == second.keys()
    for key in first:
        assert first[key].dtype == second[key].dtype
        assert first[key].shape == second[key].shape
        assert first[key].tobytes() == second[key].tobytes()


def _same_model(first, second):
    for name in ("gain", "mass", "load", "mode_step", "noise", "last_flow", "seen"):
        np.testing.assert_array_equal(getattr(first, name), getattr(second, name))
    assert first.k == second.k
    assert len(first.applied) == len(second.applied)
    for a, b in zip(first.applied, second.applied):
        for x, y in zip(a, b):
            np.testing.assert_array_equal(x, y)
    assert first.stats.get("guarded_steps", 0) == second.stats.get("guarded_steps", 0) == 0


@pytest.mark.parametrize("pulse,empty,parent", [
    (False, False, Team3FlowPreservingPressurePolicy),
    (False, True, Team3EmptyRecoveryPolicy),
    (True, False, Team3TwoStepPulsePolicy),
])
def test_each_ablation_matches_its_parent_actions_and_learner(pulse, empty, parent):
    meta, observation, _ = _layout([[1, 2, 3], [4, 5]], different_normalizers=True)
    candidate = Team3RecoveredPulsePolicy(meta, pulse_enabled=pulse,
                                           empty_confirm_enabled=empty)
    baseline = parent(meta)
    for _ in range(2):
        baseline.reset()
        candidate.reset()
        baseline.k = candidate.k = 246
        for step in range(64):
            obs = observation.copy()
            hour = (2.5 + step / 12.) % 24.
            for policy in (baseline, candidate):
                if empty and step == 0:
                    policy.empty_recovery_pending = True
                    policy.lead_scale = 4.
            now = 6. <= hour < 19.
            obs[candidate.now_col] = float(now)
            obs[candidate.count_col] = float(now) * 2.
            obs[candidate.temp_col] = 280. + .2 * step
            _same_action(baseline.get_action(obs), candidate.get_action(obs))
            _same_model(baseline, candidate)
        if empty:
            assert candidate.empty_recovery_preheat_steps > 0


def test_recovery_and_pulse_both_operate_in_one_instance_and_reset():
    _, args, _ = _toy()
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = Team3RecoveredPulsePolicy(meta)
    policy.gain[:] = .002
    policy.coupling[:] = 10.
    policy.empty_recovery_pending = True
    policy.lead_scale = 4.
    obs[policy.now_col] = 0.
    obs[policy.count_col] = 0.
    assert policy._targets(obs, np.full(3, 280.), 2.5, 0)[3]
    assert policy.empty_recovery_preheat_steps == 1
    assert not policy.pulse_eligible.any()
    assert policy.LEAD_MAX_HOURS == 3.
    obs[policy.now_col] = 1.
    obs[policy.count_col] = 1.
    policy._targets(obs, np.full(3, 295.), 12., 0)
    assert not policy.empty_recovery_pending
    assert policy.pulse_eligible.all()
    policy._dispatch(*args)
    assert policy.pulse_selected_plans == 1
    diagnostics = policy.experiment_diagnostics()
    assert diagnostics["empty_recovery_preheat_steps"] == 1
    assert diagnostics["pulse_selected_plans"] == 1
    policy.reset()
    assert not policy.empty_recovery_pending
    assert policy.empty_recovery_preheat_steps == policy.pulse_selected_plans == 0


def test_recovery_ceiling_restored_through_composed_target_chain(monkeypatch):
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = Team3RecoveredPulsePolicy(meta)
    policy.empty_recovery_pending = True
    obs[policy.now_col] = 0.
    def fail(*args):
        raise RuntimeError("target failed")
    monkeypatch.setattr(Team3AdaptiveEmptyConfirmPolicy, "_targets", fail)
    with pytest.raises(RuntimeError, match="target failed"):
        policy._targets(obs, np.full(3, 280.), 2.5, 0)
    assert policy.LEAD_MAX_HOURS == 3.


def test_composition_updates_learner_once_per_real_call(monkeypatch):
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = Team3RecoveredPulsePolicy(meta)
    observe = policy._observe
    calls = []
    def counted(reading):
        calls.append(1)
        return observe(reading)
    monkeypatch.setattr(policy, "_observe", counted)
    for _ in range(8):
        policy.get_action(obs)
    assert len(calls) == policy.k == 8
    assert policy.stats.get("guarded_steps", 0) == 0


def test_embedded_and_local_composition_match_with_both_mechanisms(tmp_path):
    manifest = builder.build(tmp_path / "package", policy="r15")
    notebook = json.loads((tmp_path / "package" / manifest["notebook"]).read_text())
    scope = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec(compile("".join(cell["source"]), cell["id"], "exec"), scope)
    meta, obs, _ = _layout([[1, 2, 3]])
    local, embedded = Team3RecoveredPulsePolicy(meta), scope["Team3RecoveredPulsePolicy"](meta)
    obs[local.now_col] = 0.
    obs[local.count_col] = 0.
    obs[local.temp_col] = 280.
    for policy in (local, embedded):
        policy.k = 246
        policy.lead_scale = 4.
        policy.empty_recovery_pending = True
    for _ in range(8):
        _same_action(local.get_action(obs), embedded.get_action(obs))
        _same_model(local, embedded)
    assert local.empty_recovery_preheat_steps > 0
    _, args, _ = _toy()
    for policy in (local, embedded):
        policy.gain[:] = .002
        policy.coupling[:] = 10.
        policy.pulse_eligible[:] = True
    first, second = local._dispatch(*args), embedded._dispatch(*args)
    for key in first:
        np.testing.assert_array_equal(first[key], second[key])
    assert local.pulse_selected_plans == embedded.pulse_selected_plans == 1
    assert manifest["dev_small_reference"]["status"] == "NOT_RUN"
    assert manifest["kaggle_score"] is None
