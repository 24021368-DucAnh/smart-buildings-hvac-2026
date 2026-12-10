"""Unit and behavioral contract tests for Team3EnergyCarbonOptPolicy."""

import numpy as np

from team.research.nmindui_20261209 import (
    Team3EnergyCarbonOptPolicy,
    Team3HeatBalancePolicy,
)


def make_fixture(nz: int = 3, comfort_window=(294.0, 297.0), include_soon: bool = True):
    """Build a synthetic metadata + observation fixture without external files."""
    names = [f"VAV_{i}_zone_air_temperature_sensor" for i in range(1, nz + 1)]
    names += [
        "ahs_ahu_1_outside_air_temperature_sensor",
        "hws_supply_water_temperature_sensor",
        "comfort_mode_now",
        "num_occupants",
    ]
    if include_soon:
        names.append("comfort_mode_soon")
    meta = {
        "n_continuous_action": 5 + 2 * nz,
        "n_discrete_action": 2,
        "observation_field_names": names,
        "zone_action_indices": {
            f"VAV_{i}": {
                "supply_air_damper_percentage_command": 5 + 2 * (i - 1),
                "reheat_valve_percentage_command": 6 + 2 * (i - 1),
            }
            for i in range(1, nz + 1)
        },
        "ahu_zone_assignments": {"ahu_1": [f"room_{i}" for i in range(1, nz + 1)]},
        "temp_indices": [0],
        "pressure_indices": [1, 4],
        "recirculation_indices": [2],
        "water_indices": [3],
        "comfort_temp_window": list(comfort_window),
        "morning_start_hour": 6,
        "evening_start_hour": 19,
    }
    base = [291.0] * nz + [260.0, 332.0, 1.0, float(nz)]
    if include_soon:
        base.append(1.0)
    obs = np.array(base, dtype=np.float32)
    return meta, obs


def assert_valid_action(action: dict, meta: dict) -> None:
    assert set(action) == {"continuous_action", "discrete_action"}
    c, d = action["continuous_action"], action["discrete_action"]
    assert c.shape == (meta["n_continuous_action"],) and c.dtype == np.float32
    assert d.shape == (meta["n_discrete_action"],) and d.dtype == np.int32
    assert np.isfinite(c).all() and (np.abs(c) <= 1.0).all()
    assert np.isin(d, [0, 1]).all()


def test_flag_off_is_bit_exact_with_r01_and_preserves_obs():
    for nz in (1, 3, 12):
        meta, obs = make_fixture(nz)
        r01 = Team3HeatBalancePolicy(meta)
        disabled = Team3EnergyCarbonOptPolicy(meta, enabled=False)
        all_flags_off = Team3EnergyCarbonOptPolicy(
            meta,
            per_ahu_preheat=False,
            adaptive_margin=False,
            off_hysteresis=False,
            exact_tou_dispatch=False,
            eod_boiler_cutoff=False,
        )
        for k in range(25):
            cur = obs.copy()
            cur[:nz] += np.float32(0.03 * k)
            before = cur.tobytes()
            expected = r01.get_action(cur)
            actual_disabled = disabled.get_action(cur)
            actual_flags_off = all_flags_off.get_action(cur)
            assert cur.tobytes() == before
            assert_valid_action(actual_disabled, meta)
            assert_valid_action(actual_flags_off, meta)
            for key in expected:
                np.testing.assert_array_equal(actual_disabled[key], expected[key])
                np.testing.assert_array_equal(actual_flags_off[key], expected[key])


def test_reset_clears_state_and_replay_is_bit_exact():
    meta, obs = make_fixture(3)
    policy = Team3EnergyCarbonOptPolicy(meta)
    expected = []
    for k in range(15):
        cur = obs.copy()
        cur[:3] += np.float32(0.05 * k)
        expected.append(policy.get_action(cur))
        assert_valid_action(expected[-1], meta)
    assert policy.stats.get("guarded_steps", 0) == 0

    policy.reset()
    assert policy.ema_coil == 0.0
    assert policy.last_action is None
    assert policy.heat_clock == 10 ** 6
    assert policy.boost_until == -1
    assert not policy._now_active
    assert not policy.applied

    fresh = Team3EnergyCarbonOptPolicy(meta)
    for k in range(15):
        cur = obs.copy()
        cur[:3] += np.float32(0.05 * k)
        actual_reset = policy.get_action(cur.copy())
        actual_fresh = fresh.get_action(cur.copy())
        for key in expected[k]:
            np.testing.assert_array_equal(actual_reset[key], expected[k][key])
            np.testing.assert_array_equal(actual_fresh[key], expected[k][key])

    # Bad observation immediately after reset must not reuse previous episode action.
    prev = policy.get_action(obs.copy())
    policy.reset()
    bad_after = policy.get_action(np.array([], dtype=np.float32))
    bad_fresh = Team3EnergyCarbonOptPolicy(meta).get_action(np.array([], dtype=np.float32))
    assert bad_after is not prev
    for key in bad_fresh:
        np.testing.assert_array_equal(bad_after[key], bad_fresh[key])


def test_per_ahu_preheat_wakes_only_cold_ahu_and_protects_warm_peers_and_holidays():
    # Two AHUs: AHU 1 serves cold zone 1 (283 K) + warm zone 2 (294.2 K),
    # AHU 2 serves warm zones 3 & 4 (294.2 K).
    nz = 4
    names = [f"VAV_{i}_zone_air_temperature_sensor" for i in range(1, nz + 1)]
    names += [
        "ahs_ahu_1_outside_air_temperature_sensor",
        "ahs_ahu_2_outside_air_temperature_sensor",
        "hws_supply_water_temperature_sensor",
        "comfort_mode_now",
        "num_occupants",
        "comfort_mode_soon",
    ]
    meta = {
        "n_continuous_action": 8 + 2 * nz,
        "n_discrete_action": 3,
        "observation_field_names": names,
        "zone_action_indices": {
            f"VAV_{i}": {
                "supply_air_damper_percentage_command": 8 + 2 * (i - 1),
                "reheat_valve_percentage_command": 9 + 2 * (i - 1),
            }
            for i in range(1, nz + 1)
        },
        "ahu_zone_assignments": {
            "ahu_1": ["room_1", "room_2"],
            "ahu_2": ["room_3", "room_4"],
        },
        "temp_indices": [0, 1],
        "pressure_indices": [2, 3, 7],
        "recirculation_indices": [4, 5],
        "water_indices": [6],
        "comfort_temp_window": [294.0, 297.0],
        "morning_start_hour": 6,
        "evening_start_hour": 19,
    }
    obs = np.array(
        [283.0, 294.2, 294.2, 294.2, 260.0, 260.0, 332.0, 0.0, 0.0, 1.0],
        dtype=np.float32,
    )
    policy = Team3EnergyCarbonOptPolicy(meta)
    estimate = np.array([283.0, 294.2, 294.2, 294.2])

    # Wait = 1.3 h (hour = 4.7 on Tuesday day = 1): AHU 1 engages all its zones (so warm
    # zone 2 stays >= comfort_low instead of 282 K setback), while AHU 2 stays idle.
    low, _, now, engaged = policy._targets(obs, estimate, 4.7, 1)
    assert not now and engaged
    assert low[0] > 282.0
    assert low[1] > 294.0  # warm zone in active AHU 1 stays protected above comfort_min
    assert low[2] == 294.0 - policy.SETBACK_COLD
    assert low[3] == 294.0 - policy.SETBACK_COLD

    # Dispatch on AHU 2 naturally stays OFF (cost_off == 0) even though global engaged is True.
    plan_ahu2 = policy._dispatch(
        np.array([2, 3]),
        estimate[2:4],
        low[2:4],
        np.full(2, 297.0 + policy.SETBACK_WARM),
        np.zeros(2),
        estimate[2:4].copy(),
        260.0,
        332.0,
        np.full(2, 2.0),
        engaged,
    )
    assert plan_ahu2["run"] == 0

    # When wait <= 0.90 and comfort_mode_soon == 0 (holiday), preheat is suppressed.
    obs_holiday = obs.copy()
    obs_holiday[-1] = 0.0
    low_h, _, _, engaged_h = policy._targets(obs_holiday, estimate, 5.5, 1)
    assert not engaged_h
    assert np.all(low_h == 294.0 - policy.SETBACK_COLD)

    # Empty morning (now=1, count=0, elapsed=0.25 >= 0.20) must preserve lead_scale.
    policy.morning_checked = False
    policy.lead_scale = 1.25
    obs_empty_morning = obs.copy()
    obs_empty_morning[7] = 1.0  # comfort_mode_now = 1
    obs_empty_morning[8] = 0.0  # num_occupants = 0
    policy._targets(obs_empty_morning, estimate, 6.25, 1)
    assert policy.lead_scale == 1.25
    assert policy.morning_checked is True


def test_off_hysteresis_coasts_inside_relaxed_daytime_margin():
    meta, obs = make_fixture(2, comfort_window=(294.0, 297.0))
    obs_day = obs.copy()
    # Set noise = 0.20 -> adaptive margin = min(0.025 + 1.40*0.20, 0.28) = 0.28 K;
    # 0.72 * margin = 0.2016 K (294.2016 K), while comfort_low = 294.28 K.
    hyst_on = Team3EnergyCarbonOptPolicy(meta, off_hysteresis=True, exact_tou_dispatch=False)
    hyst_off = Team3EnergyCarbonOptPolicy(meta, off_hysteresis=False, exact_tou_dispatch=False)
    for pol in (hyst_on, hyst_off):
        pol.noise = np.full(2, 0.20)

    # With floating ~ 294.23 K (> 294.2016 K, < 294.28 K), hyst_off sees ~0.05 K shortfall
    # (cost_off ~ 1500 > mild-ambient coil/fan cost), whereas hyst_on sees 0 shortfall and coasts.
    temp = np.array([294.23, 295.5])
    low_on, high_on, now_on, eng_on = hyst_on._targets(obs_day, temp, 10.0, 1)
    low_off, high_off, now_off, eng_off = hyst_off._targets(obs_day, temp, 10.0, 1)
    assert now_on and eng_on and hyst_on._now_active
    assert now_off and eng_off
    plan_coast = hyst_on._dispatch(
        np.array([0, 1]), temp, low_on, high_on, np.zeros(2), temp.copy(), 290.0, 332.0, np.full(2, 2.0), eng_on
    )
    plan_hold = hyst_off._dispatch(
        np.array([0, 1]), temp, low_off, high_off, np.zeros(2), temp.copy(), 290.0, 332.0, np.full(2, 2.0), eng_off
    )
    assert plan_coast["run"] == 0
    assert plan_hold["run"] == 1


def test_exact_tou_dispatch_weights_and_continuous_pressure_tightening():
    meta, _ = make_fixture(4)
    policy = Team3EnergyCarbonOptPolicy(meta)

    ew_night, cw_high = policy._weights(3.0, 1, 3.0)   # occ = 3.0 >= 0.6 * 4 -> 24000
    ew_peak, cw_low = policy._weights(15.0, 1, 0.5)   # 0 < occ = 0.5 < 0.25 * 4 -> 34000
    _, cw_mid = policy._weights(15.0, 1, 0.0)         # occ = 0 -> 30000
    assert ew_peak > ew_night
    assert cw_high == policy.CW_HIGH_OCC == 24000.0
    assert cw_mid == policy.COMFORT_W_PER_K == 30000.0
    assert cw_low == policy.CW_LOW_OCC == 34000.0

    # Active zone requires conductance slightly above 200 Pa (< 450 Pa coarse grid point).
    meta2, _ = make_fixture(2)
    policy2 = Team3EnergyCarbonOptPolicy(meta2)
    policy2._current_weights = (ew_peak, policy2.CW_HIGH_OCC)
    group = np.array([0, 1])
    temp = np.array([292.2, 295.5])
    low = np.array([294.04, 294.04])
    high = np.array([296.96, 296.96])
    policy2.grid_p = np.array([200.0, 200.0, 450.0, 450.0, 2000.0, 2000.0])
    policy2.grid_s = np.array([305.0, 285.0, 305.0, 285.0, 305.0, 285.0])
    policy2.grid_r = np.array([0.7, 0.7, 0.7, 0.7, 0.7, 0.7])
    plan = policy2._dispatch(
        group, temp, low, high, np.zeros(2), temp.copy(), 265.0, 332.0, np.full(2, 2.0), True
    )
    assert plan["run"] == 1
    assert 200.0 <= plan["pressure"] <= 2000.0
    max_req_ratio = np.max(plan["conductance"] / (policy2.AIR_WK * 2.0))
    expected_p = max(200.0, 2000.0 * (max_req_ratio ** 2))
    assert plan["pressure"] <= expected_p + 1e-6


def test_eod_boiler_cutoff_drops_to_310k_after_day_end_and_on_empty_holiday():
    nz = 2
    names = [f"VAV_{i}_zone_air_temperature_sensor" for i in range(1, nz + 1)]
    names += [
        "ahs_ahu_1_outside_air_temperature_sensor",
        "hws_supply_water_temperature_sensor",
        "comfort_mode_now",
        "num_occupants",
        "hod_sin_000",
        "hod_cos_000",
    ]
    meta = {
        "n_continuous_action": 5 + 2 * nz,
        "n_discrete_action": 2,
        "observation_field_names": names,
        "zone_action_indices": {
            f"VAV_{i}": {
                "supply_air_damper_percentage_command": 5 + 2 * (i - 1),
                "reheat_valve_percentage_command": 6 + 2 * (i - 1),
            }
            for i in range(1, nz + 1)
        },
        "ahu_zone_assignments": {"ahu_1": [f"room_{i}" for i in range(1, nz + 1)]},
        "temp_indices": [0],
        "pressure_indices": [1, 4],
        "recirculation_indices": [2],
        "water_indices": [3],
        "comfort_temp_window": [294.0, 297.0],
        "morning_start_hour": 6,
        "evening_start_hour": 19,
    }
    angle_eve = 19.5 * np.pi / 12.0
    obs_evening = np.array(
        [293.0, 293.0, 260.0, 332.0, 0.0, 0.0, np.sin(angle_eve), np.cos(angle_eve)],
        dtype=np.float32,
    )
    opt = Team3EnergyCarbonOptPolicy(meta, eod_boiler_cutoff=True)
    no_eod = Team3EnergyCarbonOptPolicy(meta, eod_boiler_cutoff=False)
    for pol in (opt, no_eod):
        pol.heat_clock = 5
    act_opt = opt.get_action(obs_evening.copy())
    act_no_eod = no_eod.get_action(obs_evening.copy())
    assert act_opt["continuous_action"][3] == np.float32(-1.0)
    assert act_no_eod["continuous_action"][3] > np.float32(-0.5)

    # Empty holiday morning (now=1, count=0, hour=8.0 -> elapsed=2.0 >= confirm_h):
    # engaged becomes False while now is True, so boiler also drops to 310 K.
    angle_hol = 8.0 * np.pi / 12.0
    obs_holiday_empty = np.array(
        [293.0, 293.0, 260.0, 332.0, 1.0, 0.0, np.sin(angle_hol), np.cos(angle_hol)],
        dtype=np.float32,
    )
    opt2 = Team3EnergyCarbonOptPolicy(meta, eod_boiler_cutoff=True)
    no_eod2 = Team3EnergyCarbonOptPolicy(meta, eod_boiler_cutoff=False)
    for pol in (opt2, no_eod2):
        pol.heat_clock = 5
    act_hol_opt = opt2.get_action(obs_holiday_empty.copy())
    act_hol_no = no_eod2.get_action(obs_holiday_empty.copy())
    assert act_hol_opt["continuous_action"][3] == np.float32(-1.0)
    assert act_hol_no["continuous_action"][3] > np.float32(-0.5)
