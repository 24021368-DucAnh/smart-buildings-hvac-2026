"""Unit and contract tests for ComposerV3Policy (compatible with both unittest and pytest)."""

import time
import unittest
import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from composer_v3_policy import ComposerV3Policy


def _make_synthetic_building():
    """Minimal 1-AHU, 3-zone building metadata matching official smart_buildings schema."""
    field_names = [
        "hod_sin_000", "hod_cos_000", "dow_sin_000", "dow_cos_000",
        "comfort_mode_now", "comfort_mode_soon",
        "ahs_ahu_1_outside_air_temperature_sensor",
        "VAV_1_zone_air_temperature_sensor",
        "VAV_2_zone_air_temperature_sensor",
        "VAV_3_zone_air_temperature_sensor",
        "VAV_1_zone_air_heating_temperature_setpoint_sensor",
        "VAV_1_zone_air_cooling_temperature_setpoint_sensor",
        "VAV_2_zone_air_heating_temperature_setpoint_sensor",
        "VAV_2_zone_air_cooling_temperature_setpoint_sensor",
        "VAV_3_zone_air_heating_temperature_setpoint_sensor",
        "VAV_3_zone_air_cooling_temperature_setpoint_sensor",
    ]
    # Continuous indices:
    # 0: AHU1 SAT, 1: AHU1 static pressure, 2: AHU1 recirc,
    # 3: HWS water temp, 4: HWS water pressure,
    # 5..10: VAV1..3 damper & reheat
    meta = {
        "observation_field_names": field_names,
        "n_discrete_action": 2,
        "n_continuous_action": 11,
        "zone_to_ahu": {"VAV_1": "ahu_1", "VAV_2": "ahu_1", "VAV_3": "ahu_1"},
        "comfort_temp_window": (294.0, 297.0),
        "eco_temp_window": (288.0, 302.0),
        "morning_start_hour": 6,
        "evening_start_hour": 18,
        "observation_normalization_metadata": {
            "zone_air_temperature_sensor": {"sample_mean": 295.0, "sample_std": 5.0},
        },
        "ahu_zone_assignments": {"ahu_1": ["VAV_1", "VAV_2", "VAV_3"]},
        "temp_indices": [0],
        "pressure_indices": [1, 4],
        "recirculation_indices": [2],
        "water_indices": [3],
        "zone_action_indices": {
            "VAV_1": {"supply_air_damper_percentage_command": 5, "reheat_valve_percentage_command": 6},
            "VAV_2": {"supply_air_damper_percentage_command": 7, "reheat_valve_percentage_command": 8},
            "VAV_3": {"supply_air_damper_percentage_command": 9, "reheat_valve_percentage_command": 10},
        },
    }
    action_spec = {
        "continuous_action": type("Box", (), {"shape": (11,)})(),
        "discrete_action": type("MD", (), {"shape": (2,)})(),
    }
    return meta, action_spec


def _make_obs(t_zones_k, hour=10, day=1, comfort_now=1.0, comfort_soon=1.0, oat_k=298.0):
    h_ang = 2.0 * np.pi * (hour + 0.5) / 24.0
    d_ang = 2.0 * np.pi * (day + 0.5) / 7.0
    t_norm = [(t - 295.0) / 5.0 for t in t_zones_k]
    return np.array([
        np.sin(h_ang), np.cos(h_ang), np.sin(d_ang), np.cos(d_ang),
        comfort_now, comfort_soon, oat_k,
        t_norm[0], t_norm[1], t_norm[2],
        294.0, 297.0, 294.0, 297.0, 294.0, 297.0,
    ], dtype=np.float32)


class TestComposerV3Contracts(unittest.TestCase):
    def setUp(self):
        self.meta, self.spec = _make_synthetic_building()

    def test_all_flags_off_matches_pid_water_bit_exact(self):
        base = PIDWaterResetPolicy(self.meta, self.spec)
        off = ComposerV3Policy(
            self.meta, self.spec,
            enable_zone_a=False, enable_worstzone_b=False,
            enable_trim_respond_c=False, enable_hws_cooling_off_c=False,
            enable_sat_guard_c=False,
        )
        for temps in ([295.0, 295.5, 296.0], [299.5, 298.0, 297.5], [291.0, 292.0, 293.0]):
            obs = _make_obs(temps)
            a_base = base.get_action(obs)
            a_off = off.get_action(obs)
            self.assertTrue(np.array_equal(a_base["continuous_action"], a_off["continuous_action"]))
            self.assertTrue(np.array_equal(a_base["discrete_action"], a_off["discrete_action"]))

    def test_no_input_mutation(self):
        pol = ComposerV3Policy(self.meta, self.spec)
        obs = _make_obs([299.0, 295.0, 295.0])
        obs_snap = obs.copy()
        dummy = {
            "continuous_action": np.zeros(11, dtype=np.float32),
            "discrete_action": np.zeros(2, dtype=np.int32),
        }
        cont_snap = dummy["continuous_action"].copy()
        _ = pol.zone_controller.adjust(obs, dummy)
        self.assertTrue(np.array_equal(obs, obs_snap))
        self.assertTrue(np.array_equal(dummy["continuous_action"], cont_snap))

    def test_reset_isolation_bit_exact(self):
        pol = ComposerV3Policy(self.meta, self.spec)
        obs1 = _make_obs([295.0, 295.0, 299.8])  # outlier VAV_3
        a_first = pol.get_action(obs1)
        for _ in range(10):
            pol.get_action(obs1)
        pol.reset()
        a_after = pol.get_action(obs1)
        self.assertTrue(np.array_equal(a_first["continuous_action"], a_after["continuous_action"]))
        self.assertTrue(np.array_equal(a_first["discrete_action"], a_after["discrete_action"]))
        self.assertEqual(len(pol._wz_prev), 1)
        pol.reset()
        self.assertEqual(len(pol._wz_prev), 0)
        self.assertTrue(all(v == 0.0 for v in pol.zone_controller.zone_integrals.values()))

    def test_worstzone_requires_two_steps_and_clears_on_nan(self):
        pol = ComposerV3Policy(self.meta, self.spec, enable_trim_respond_c=False, enable_hws_cooling_off_c=False)
        # Mean is 296.6 K (inside 294-297), VAV_3 is 299.8 K (+2.8 K > 1.5 K)
        obs = _make_obs([295.0, 295.0, 299.8])
        a1 = pol.get_action(obs)
        self.assertEqual(a1["discrete_action"][0], 0, "Step 1 should not trigger WorstZone yet")
        a2 = pol.get_action(obs)
        self.assertEqual(a2["discrete_action"][0], 1, "Step 2 consecutive outlier must trigger AHU ON")

        # Inject NaN into VAV_1 -> must clear pending state & stay finite
        obs_nan = obs.copy()
        obs_nan[7] = np.nan
        a_nan = pol.get_action(obs_nan)
        self.assertTrue(np.all(np.isfinite(a_nan["continuous_action"])))
        self.assertEqual(len(pol._wz_prev), 0)

    def test_full_nan_observation_safe_fallback(self):
        pol = ComposerV3Policy(self.meta, self.spec)
        obs_nan = np.full(16, np.nan, dtype=np.float32)
        a = pol.get_action(obs_nan)
        self.assertTrue(np.all(np.isfinite(a["continuous_action"])))
        self.assertTrue(np.all(a["discrete_action"] == 0))

    def test_hws_cooling_off_turns_pump_off_when_pure_cooling(self):
        pol = ComposerV3Policy(self.meta, self.spec)
        obs_hot = _make_obs([300.0, 300.0, 300.0])
        a = pol.get_action(obs_hot)
        self.assertEqual(a["discrete_action"][0], 1, "AHU must run for cooling")
        self.assertEqual(a["discrete_action"][1], 0, "HWS pump must be OFF in pure cooling")
        self.assertEqual(float(a["continuous_action"][3]), -1.0)
        self.assertEqual(float(a["continuous_action"][4]), -1.0)

    def test_asymmetric_trim_respond_static_pressure(self):
        pol = ComposerV3Policy(self.meta, self.spec)
        # Heating: dampers capped at 0.35 -> target_p <= 0.20 + 0.80*0.35 = 0.48 -> norm <= -0.04
        obs_cold = _make_obs([290.0, 290.0, 290.0])
        a = pol.get_action(obs_cold)
        p_norm = float(a["continuous_action"][1])
        self.assertLessEqual(p_norm, 0.0, "Heating static pressure must be trimmed below 50% when dampers capped")

    def test_latency_under_budget(self):
        pol = ComposerV3Policy(self.meta, self.spec)
        obs = _make_obs([295.0, 295.0, 299.5])
        lats = []
        for _ in range(200):
            t0 = time.perf_counter()
            pol.get_action(obs)
            lats.append((time.perf_counter() - t0) * 1000.0)
        p99 = float(np.percentile(lats, 99))
        self.assertLess(p99, 5.0, f"p99 latency too high: {p99:.3f} ms")


if __name__ == "__main__":
    unittest.main(verbosity=2)
