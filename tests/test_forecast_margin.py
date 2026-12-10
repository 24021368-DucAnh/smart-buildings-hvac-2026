"""R08 issued-forecast timing, quantile direction and notebook equivalence."""

import json

import numpy as np

from team.research.nmindui_20261209.forecast_margin import Team3ForecastMarginPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout


def test_flag_off_preserves_r04_actions_and_reset():
    meta, obs, _ = _layout([[1, 2, 3], [4, 5]])
    baseline = Team3FlowPreservingPressurePolicy(meta)
    candidate = Team3ForecastMarginPolicy(meta, forecast_margin_enabled=False)
    for _ in range(2):
        baseline.reset()
        candidate.reset()
        for _ in range(8):
            a, b = baseline.get_action(obs), candidate.get_action(obs)
            for key in a:
                np.testing.assert_array_equal(a[key], b[key])
            np.testing.assert_array_equal(baseline.gain, candidate.gain)
    assert candidate.margin_feedback_zone_samples == 0


def test_feedback_arrives_only_at_due_call_and_learns_error_direction():
    meta, _, _ = _layout([[1, 2, 3]])
    candidate = Team3ForecastMarginPolicy(meta)
    candidate.margin_forecasts = [(2, np.full(3, 294.), np.ones(3, dtype=bool), np.full((2, 3), .075))]
    candidate.margin_valid_readings[:] = True
    for k in (0, 1):
        candidate.k = k
        candidate._observe(np.full(3, 293.))
        assert candidate.margin_feedback_zone_samples == 0
    candidate.k = 2
    candidate._observe(np.full(3, 293.))
    np.testing.assert_allclose(candidate.margin_quantiles[0], .0845)
    np.testing.assert_allclose(candidate.margin_quantiles[1], .0745)
    np.testing.assert_array_equal(candidate.margin_sample_counts, 1)
    candidate.k = 3
    candidate._observe(np.full(3, 293.))
    np.testing.assert_array_equal(candidate.margin_sample_counts, 1)


def test_issued_forecast_is_frozen_and_invalid_raw_sensor_is_excluded():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3ForecastMarginPolicy(meta)
    candidate.get_action(obs)
    due, forecast, _, _ = candidate.margin_forecasts[0]
    assert due == 2
    assert not np.shares_memory(forecast, candidate.debug[0])
    candidate.get_action(obs)
    assert candidate.margin_feedback_zone_samples == 0
    invalid = obs.copy()
    invalid[candidate.temp_col[0]] = np.nan
    candidate.get_action(invalid)
    assert candidate.margin_sample_counts[0] == 0
    np.testing.assert_array_equal(candidate.margin_sample_counts[1:], 1)
    candidate.reset()
    assert candidate.margin_forecasts == []
    assert candidate.margin_feedback_zone_samples == 0


def test_occupied_margins_use_separate_tails_and_keep_released_rooms():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3ForecastMarginPolicy(meta)
    candidate.margin_sample_counts[:] = 48
    candidate.margin_quantiles[0] = .01
    candidate.margin_quantiles[1] = .3
    candidate.sense_dead = False
    candidate.leaving = True
    candidate.released[1] = True
    low, high, now, engaged = candidate._targets(obs, np.full(3, 295.), 12., 0)
    assert now and engaged
    np.testing.assert_allclose(low[[0, 2]], candidate.comfort[0] + .07)
    np.testing.assert_allclose(high[[0, 2]], candidate.comfort[1] - .36)
    assert low[1] == candidate.comfort[0] - candidate.OCC_RELEASE_COLD
    assert high[1] == candidate.comfort[1] + candidate.OCC_RELEASE_WARM


def test_embedded_controller_matches_after_calibration(tmp_path):
    manifest = builder.build(tmp_path / "package", policy="r08")
    notebook = json.loads((tmp_path / "package" / manifest["notebook"]).read_bytes())
    scope = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code" and cell["id"] not in ("bootstrap", "official-server"):
            exec(compile("".join(cell["source"]), cell["id"], "exec"), scope)
    meta, obs, _ = _layout([[1, 2, 3]])
    local = Team3ForecastMarginPolicy(meta)
    embedded = scope["Team3ForecastMarginPolicy"](meta)
    for _ in range(64):
        a, b = local.get_action(obs), embedded.get_action(obs)
        for key in a:
            np.testing.assert_array_equal(a[key], b[key])
    assert local.margin_used_steps > 0
    assert local.stats.get("guarded_steps", 0) == 0


def test_forecast_from_invalid_issue_sensor_is_never_calibrated():
    meta, obs, _ = _layout([[1, 2, 3]])
    candidate = Team3ForecastMarginPolicy(meta)
    invalid = obs.copy()
    invalid[candidate.temp_col[0]] = np.nan
    candidate.get_action(invalid)
    candidate.get_action(obs)
    candidate.get_action(obs)
    assert candidate.margin_sample_counts[0] == 0
    np.testing.assert_array_equal(candidate.margin_sample_counts[1:], 1)


def test_delayed_update_uses_threshold_stored_with_the_forecast():
    meta, _, _ = _layout([[1, 2, 3]])
    candidate = Team3ForecastMarginPolicy(meta)
    candidate.margin_quantiles[:] = .085
    candidate.margin_valid_readings[:] = True
    candidate.margin_forecasts = [(2, np.full(3, 294.), np.ones(3, dtype=bool), np.full((2, 3), .075))]
    candidate.k = 2
    candidate._observe(np.full(3, 293.92))
    np.testing.assert_allclose(candidate.margin_quantiles[0], .0945)
    np.testing.assert_allclose(candidate.margin_quantiles[1], .0845)
