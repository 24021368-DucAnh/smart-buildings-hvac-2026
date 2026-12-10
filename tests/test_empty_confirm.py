"""Contract and unit checks for R09 adaptive statistical empty-day confirmation."""

import pytest
import numpy as np

from team.research.nmindui_20261209.empty_confirm import Team3AdaptiveEmptyConfirmPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import run_nmindui_pressure as core
from team_tools import run_nmindui_r09 as runner
from test_nmindui_pressure_trim import _layout


def _set_obs(obs, policy, *, now: bool, count: float):
    updated = obs.copy()
    updated[policy.now_col] = 1.0 if now else 0.0
    updated[policy.count_col] = float(count)
    return updated


def test_flag_off_preserves_r04_actions_and_reset():
    meta, obs, _ = _layout([[1, 2, 3], [4, 5]])
    baseline = Team3FlowPreservingPressurePolicy(meta)
    candidate = Team3AdaptiveEmptyConfirmPolicy(meta, empty_confirm_enabled=False)
    for _ in range(2):
        baseline.reset()
        candidate.reset()
        candidate.empty_occupied_days = 3
        candidate.peak = 120.0
        for step in range(8):
            step_obs = _set_obs(obs, candidate, now=True, count=0.0 if step >= 2 else 2.0)
            a, b = baseline.get_action(step_obs), candidate.get_action(step_obs)
            for key in a:
                np.testing.assert_array_equal(a[key], b[key])
            np.testing.assert_array_equal(baseline.gain, candidate.gain)
    assert candidate.empty_early_confirm_steps == 0
    assert candidate._adaptive_confirm_hours() == pytest.approx(candidate.EMPTY_CONFIRM_HOURS)


def test_no_early_confirm_before_first_occupied_day_or_when_sense_dead():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3AdaptiveEmptyConfirmPolicy(meta)
    candidate.peak = 158.0
    assert candidate.empty_occupied_days == 0
    assert candidate._adaptive_confirm_hours() == pytest.approx(1.0)

    candidate.empty_occupied_days = 2
    candidate.sense_dead = True
    assert candidate._adaptive_confirm_hours() == pytest.approx(1.0)

    candidate.sense_dead = False
    no_count_obs = _set_obs(obs, candidate, now=True, count=0.0)
    candidate.count_col = None
    assert candidate._adaptive_confirm_hours() == pytest.approx(1.0)

    est = np.full(3, 294.5)
    _, _, now, engaged = candidate._targets(no_count_obs, est, 6.25, 0)
    assert now and engaged


@pytest.mark.parametrize(
    "peak,latest_arrival_h,expected_steps",
    [
        (158.0, 0.0, 3),
        (74.0, 0.0, 5),
        (35.0, 0.0, 10),
        (10.0, 0.0, 12),
        (158.0, 0.5, 8),
    ],
)
def test_geometric_tail_and_arrival_floor_bounds(peak, latest_arrival_h, expected_steps):
    meta, _, _ = _layout([[1, 2, 3]])
    candidate = Team3AdaptiveEmptyConfirmPolicy(meta)
    candidate.empty_occupied_days = 1
    candidate.peak = peak
    candidate.empty_latest_first_arrival_h = latest_arrival_h
    assert candidate._adaptive_confirm_hours() == pytest.approx(expected_steps / 12.0)


def test_early_empty_confirm_triggers_and_recovers_immediately_on_late_arrival():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3AdaptiveEmptyConfirmPolicy(meta)
    est = np.full(3, 294.5)

    # Day 1 occupied: arrives at 06:05, peak reaches 74 -> confirm_h = 5/12 on next empty day.
    occ_morning = _set_obs(obs, candidate, now=True, count=74.0)
    candidate._sense(occ_morning)
    candidate._sense(occ_morning)
    _, _, now, engaged = candidate._targets(occ_morning, est, 6.0 + 1.0 / 12.0, 0)
    assert now and engaged
    assert candidate.empty_day_had_occupants is True
    assert candidate.empty_day_first_arrival_h == pytest.approx(1.0 / 12.0)

    # Transition to night closes Day 1 cleanly.
    night_obs = _set_obs(obs, candidate, now=False, count=0.0)
    candidate._targets(night_obs, est, 19.0, 0)
    assert candidate.empty_occupied_days == 1
    assert candidate.empty_latest_first_arrival_h == pytest.approx(1.0 / 12.0)
    assert candidate._adaptive_confirm_hours() == pytest.approx(5.0 / 12.0)

    # Day 2 empty: at 06:20 (4/12 h) still engaged; at 06:25 (5/12 h) confirmed empty early.
    empty_obs = _set_obs(obs, candidate, now=True, count=0.0)
    _, _, now, engaged = candidate._targets(empty_obs, est, 6.0 + 4.0 / 12.0, 1)
    assert now and engaged
    assert candidate.empty_early_confirm_steps == 0

    low, high, now, engaged = candidate._targets(empty_obs, est, 6.0 + 5.0 / 12.0, 1)
    assert now and not engaged
    np.testing.assert_allclose(low, candidate.comfort[0] - candidate.SETBACK_COLD)
    np.testing.assert_allclose(high, candidate.comfort[1] + candidate.SETBACK_WARM)
    assert candidate.empty_early_confirm_steps == 1

    # Late arrival at 06:30 restores comfort immediately and logs recovery.
    late_occ = _set_obs(obs, candidate, now=True, count=1.0)
    low, high, now, engaged = candidate._targets(late_occ, est, 6.5, 1)
    assert now and engaged
    assert np.all(low > candidate.comfort[0]) and np.all(high < candidate.comfort[1])
    assert candidate.empty_false_confirm_recoveries == 1

    # Even if occupants briefly drop to 0 later the same day, do not re-trigger early confirm.
    _, _, now, engaged = candidate._targets(empty_obs, est, 6.75, 1)
    assert now and engaged
    assert candidate.empty_early_confirm_steps == 1


def test_float32_clock_rounding_tolerance():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3AdaptiveEmptyConfirmPolicy(meta)
    candidate.empty_occupied_days = 1
    candidate.peak = 74.0
    candidate.empty_latest_first_arrival_h = 1.0 / 12.0
    est = np.full(3, 294.5)
    empty_obs = _set_obs(obs, candidate, now=True, count=0.0)

    _, _, _, engaged_early = candidate._targets(empty_obs, est, 6.0 + 4.0 / 12.0, 1)
    assert engaged_early is True

    _, _, _, engaged_due = candidate._targets(empty_obs, est, 6.0 + 5.0 / 12.0 - 5e-7, 1)
    assert engaged_due is False
    assert candidate.empty_early_confirm_steps == 1


def test_reset_clears_all_r09_state():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3AdaptiveEmptyConfirmPolicy(meta)
    candidate.empty_occupied_days = 4
    candidate.empty_day_had_occupants = True
    candidate.empty_day_first_arrival_h = 0.25
    candidate.empty_latest_first_arrival_h = 0.5
    candidate.empty_prev_now = True
    candidate.empty_early_confirmed_today = True
    candidate.empty_early_confirm_steps = 12
    candidate.empty_false_confirm_recoveries = 2
    candidate.empty_last_confirm_h = 0.25

    candidate.reset()
    assert candidate.empty_occupied_days == 0
    assert candidate.empty_day_had_occupants is False
    assert candidate.empty_day_first_arrival_h is None
    assert candidate.empty_latest_first_arrival_h == 0.0
    assert candidate.empty_prev_now is False
    assert candidate.empty_early_confirmed_today is False
    assert candidate.empty_early_confirm_steps == 0
    assert candidate.empty_false_confirm_recoveries == 0
    assert candidate.empty_last_confirm_h == pytest.approx(1.0)


def test_r09_runner_gates_require_candidate_activation_and_empty_confirm():
    scen = "building_train_1/fairbanks_1"
    driver = {
        "status": "SUCCEEDED_FULL",
        "failure": None,
        "steps": 8640,
        "source_sha": "a" * 40,
        "contract_reset_precondition": {"status": "OK"},
    }
    base_metrics = {
        "loss": 0.042,
        "weighted_comfort_loss": 0.0007,
        "weighted_cost_loss": 0.012,
        "weighted_carbon_loss": 0.0293,
        "diagnostics": {"trimmed_plans": 500},
    }
    assembled = {
        "policies": {
            runner.BASELINE: {"mean_loss": 0.0113},
            runner.CANDIDATE: {"mean_loss": 0.0112},
        }
    }

    with runner.configured_core():
        # Case A: baseline trimmed, candidate trimmed_plans == 0 -> activation MUST fail.
        cand_no_trim = {
            **base_metrics,
            "loss": 0.0419,
            "diagnostics": {"trimmed_plans": 0, "empty_early_confirm_steps": 10},
        }
        rep_a = core._report(
            driver,
            {(scen, runner.BASELINE): base_metrics, (scen, runner.CANDIDATE): cand_no_trim},
            (scen,),
            assembled,
        )
        assert rep_a["gates"]["activation"] is False
        assert rep_a["gates"]["empty_confirm_activation"] is True
        assert rep_a["status"] == "KEEP_R04"

        # Case B: candidate trimmed, empty_early_confirm_steps == 0 -> empty_confirm_activation MUST fail.
        cand_no_empty = {
            **base_metrics,
            "loss": 0.0419,
            "diagnostics": {"trimmed_plans": 500, "empty_early_confirm_steps": 0},
        }
        rep_b = core._report(
            driver,
            {(scen, runner.BASELINE): base_metrics, (scen, runner.CANDIDATE): cand_no_empty},
            (scen,),
            assembled,
        )
        assert rep_b["gates"]["activation"] is True
        assert rep_b["gates"]["empty_confirm_activation"] is False
        assert rep_b["status"] == "KEEP_R04"

        # Case C: all gates pass -> ELIGIBLE_FOR_REVIEW.
        cand_ok = {
            **base_metrics,
            "loss": 0.0419,
            "diagnostics": {"trimmed_plans": 500, "empty_early_confirm_steps": 14},
        }
        rep_c = core._report(
            driver,
            {(scen, runner.BASELINE): base_metrics, (scen, runner.CANDIDATE): cand_ok},
            (scen,),
            assembled,
        )
        assert all(rep_c["gates"].values()) is True
        assert rep_c["activation_observed"] is True
        assert rep_c["status"] == "ELIGIBLE_FOR_REVIEW"


def test_r09_notebook_matches_local_controller_after_day_learning(tmp_path):
    import json
    from team_tools import build_r04_milestone as builder

    manifest = builder.build(tmp_path / "package", policy="r09")
    notebook = json.loads((tmp_path / "package" / manifest["notebook"]).read_bytes())
    scope = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec(compile("".join(cell["source"]), cell["id"], "exec"), scope)
    meta, obs, _ = _layout([[1, 2, 3]])
    local = Team3AdaptiveEmptyConfirmPolicy(meta)
    embedded = scope["Team3AdaptiveEmptyConfirmPolicy"](meta)
    for policy in (local, embedded):
        policy.empty_occupied_days = 1
        policy.peak = 74.
        policy.empty_latest_first_arrival_h = 1. / 12.
    for count in (0., 0., 1., 2., 0.):
        step = _set_obs(obs, local, now=True, count=count)
        a, b = local.get_action(step), embedded.get_action(step)
        for key in a:
            np.testing.assert_array_equal(a[key], b[key])
    assert manifest["selected_policy"] == "Team3AdaptiveEmptyConfirmPolicy"
