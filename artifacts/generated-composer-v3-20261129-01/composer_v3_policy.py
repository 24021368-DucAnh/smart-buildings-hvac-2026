"""Composer V3 Policy: Clean 3-Layer Modular HVAC Controller (A + B + C) on PIDWaterResetPolicy.

Ownership & Architecture:
  - Base:     Official PIDWaterResetPolicy (Apache-2.0, starter-kit 1fb7560 / repo 6fb101e)
  - Layer A:  CleanZoneController (Member A Stage1 e2c9ae5) + contract fixes
              (clean reset(), no input mutation, enable flag, NaN sensor guard)
  - Layer B:  Bounded Persistent WorstZone Supervisory Signal (Member B 27/11 + NaN/Inf guard)
  - Layer C:  Plant Continuous Optimizer (Proposal for Member C / G3 Composer):
                (1) Asymmetric Damper-based Static Pressure Trim & Respond
                    - Cooling: target_p = clip(0.10 + 0.90 * max_damper, 0.10, 1.0)
                    - Heating: target_p = clip(0.20 + 0.80 * max_damper, 0.10, 1.0)
                (2) HWS Cooling-Off Fix (pump & water pressure OFF when no AHU heats and
                    max_reheat <= 0.02; keeps official PIDWaterReset water_temp during heating)
                (3) Anti-Simultaneous Heating/Cooling SAT Guard (u >= -0.35 when AHU max_reheat > 0.15)

Contract Guarantees:
  - All layers are independently toggled via boolean flags.
  - With all flags False, output matches official PIDWaterResetPolicy bit-for-bit.
  - reset() clears all internal state (PID states, water integral, zone integrals, worst-zone tracker).
  - Never mutates caller-supplied observation or action arrays.
  - NaN/Inf resilient on both zone temperature sensors and cyclic time features.
"""

from collections.abc import Mapping
from typing import Any
import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy


class CleanZoneController:
    """Member A Stage1 (e2c9ae5) ZoneController with clean reset(), no-mutation, and NaN guard."""

    def __init__(
        self,
        building_meta_data: Mapping[str, Any],
        zone_damper_full_k: float = 2.0,
        zone_reheat_full_k: float = 1.0,
        max_heating_damper: float = 0.35,
        heating_damper_start_k: float = 1.0,
        ki: float = 0.05,
        integral_limit: float = 2.0,
        integral_decay: float = 0.85,
        enabled: bool = True,
    ) -> None:
        self.metadata = building_meta_data
        self.zone_damper_full_k = zone_damper_full_k
        self.zone_reheat_full_k = zone_reheat_full_k
        self.max_heating_damper = max_heating_damper
        self.heating_damper_start_k = heating_damper_start_k
        self.integral_decay = integral_decay
        self.integral_limit = integral_limit
        self.ki = ki
        self.enabled = enabled

        self.comfort_temp_window = building_meta_data["comfort_temp_window"]
        self.eco_temp_window = building_meta_data["eco_temp_window"]
        self.morning_start_hour = building_meta_data["morning_start_hour"]
        self.evening_start_hour = building_meta_data["evening_start_hour"]

        norm_meta = building_meta_data["observation_normalization_metadata"]
        self.temp_mean = norm_meta["zone_air_temperature_sensor"]["sample_mean"]
        self.temp_std = norm_meta["zone_air_temperature_sensor"]["sample_std"]

        field_names = building_meta_data["observation_field_names"]
        self.hod_sin_idx = field_names.index("hod_sin_000")
        self.hod_cos_idx = field_names.index("hod_cos_000")
        self.dow_sin_idx = field_names.index("dow_sin_000")
        self.dow_cos_idx = field_names.index("dow_cos_000")
        self.comfort_now_idx = field_names.index("comfort_mode_now") if "comfort_mode_now" in field_names else None
        self.comfort_soon_idx = field_names.index("comfort_mode_soon") if "comfort_mode_soon" in field_names else None

        self.zones: list[tuple[str, int, int | None, int | None, int | None, int | None]] = []
        self.zone_integrals: dict[str, float] = {}
        zone_action_indices = building_meta_data["zone_action_indices"]
        zone_temp_field_index = {
            name: i for i, name in enumerate(field_names) if "zone_air_temperature" in name
        }
        for vav_id, actions in zone_action_indices.items():
            temp_field = f"{vav_id}_zone_air_temperature_sensor"
            if temp_field in zone_temp_field_index:
                obs_idx = zone_temp_field_index[temp_field]
                damper_idx = actions.get("supply_air_damper_percentage_command")
                reheat_idx = actions.get("reheat_valve_percentage_command")
                heat_sp_field = f"{vav_id}_zone_air_heating_temperature_setpoint_sensor"
                cool_sp_field = f"{vav_id}_zone_air_cooling_temperature_setpoint_sensor"
                heat_sp_idx = field_names.index(heat_sp_field) if heat_sp_field in field_names else None
                cool_sp_idx = field_names.index(cool_sp_field) if cool_sp_field in field_names else None
                self.zones.append((vav_id, obs_idx, damper_idx, reheat_idx, heat_sp_idx, cool_sp_idx))
                self.zone_integrals[vav_id] = 0.0

    def reset(self) -> None:
        for k in self.zone_integrals:
            self.zone_integrals[k] = 0.0

    def _denormalize_temp(self, normalized_val: float) -> float:
        return float(normalized_val) * self.temp_std + self.temp_mean

    def _get_target_band(self, obs: np.ndarray) -> tuple[float, float]:
        angle_h = np.arctan2(obs[self.hod_sin_idx], obs[self.hod_cos_idx])
        if angle_h < 0:
            angle_h += 2 * np.pi
        hour = int(np.floor(24 * angle_h / (2 * np.pi)))
        angle_d = np.arctan2(obs[self.dow_sin_idx], obs[self.dow_cos_idx])
        if angle_d < 0:
            angle_d += 2 * np.pi
        day = int(np.floor(7 * angle_d / (2 * np.pi)))
        if day < 5 and self.morning_start_hour <= hour < self.evening_start_hour:
            return self.comfort_temp_window
        return self.eco_temp_window

    def adjust(self, obs: np.ndarray, action: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
        out = {
            "continuous_action": action["continuous_action"].copy(),
            "discrete_action": action["discrete_action"].copy(),
        }
        if not self.enabled:
            return out

        continuous = out["continuous_action"]
        low_default, high_default = self._get_target_band(obs)
        is_preconditioning = (
            self.comfort_now_idx is not None
            and self.comfort_soon_idx is not None
            and np.isfinite(obs[self.comfort_now_idx])
            and np.isfinite(obs[self.comfort_soon_idx])
            and obs[self.comfort_now_idx] < 0.5
            and obs[self.comfort_soon_idx] >= 0.5
        )
        for vav_id, obs_idx, damper_idx, reheat_idx, heat_sp_idx, cool_sp_idx in self.zones:
            raw_t = obs[obs_idx]
            if not np.isfinite(raw_t):
                continue
            temp_k = self._denormalize_temp(raw_t)
            low = float(obs[heat_sp_idx]) if heat_sp_idx is not None else low_default
            high = float(obs[cool_sp_idx]) if cool_sp_idx is not None else high_default
            if is_preconditioning:
                low, high = self.comfort_temp_window
            if not (np.isfinite(low) and np.isfinite(high) and low < high):
                low, high = low_default, high_default

            error_heat = max(0.0, low - temp_k)
            error_cool = max(0.0, temp_k - high)
            signed_error = error_heat - error_cool
            integral = self.zone_integrals[vav_id]
            if signed_error == 0.0:
                integral *= self.integral_decay
            elif integral * signed_error < 0.0:
                integral = self.ki * signed_error
            else:
                integral += self.ki * signed_error
            integral = float(np.clip(integral, -self.integral_limit, self.integral_limit))
            self.zone_integrals[vav_id] = integral

            effort_heat = error_heat + max(0.0, integral)
            effort_cool = error_cool + max(0.0, -integral)

            if error_heat > 0.0:
                if reheat_idx is not None:
                    heat_ratio = min(1.0, effort_heat / self.zone_reheat_full_k)
                    continuous[reheat_idx] = np.float32(2.0 * heat_ratio - 1.0)
                if damper_idx is not None:
                    if effort_heat <= self.heating_damper_start_k:
                        heat_damper_ratio = 0.0
                    else:
                        extra_cold = max(0.0, effort_heat - self.heating_damper_start_k)
                        heat_damper_ratio = min(
                            self.max_heating_damper,
                            (extra_cold / self.zone_damper_full_k) * self.max_heating_damper,
                        )
                    continuous[damper_idx] = np.float32(2.0 * heat_damper_ratio - 1.0)
            elif error_cool > 0.0:
                if reheat_idx is not None:
                    continuous[reheat_idx] = np.float32(-1.0)
                if damper_idx is not None:
                    cool_ratio = min(1.0, effort_cool / self.zone_damper_full_k)
                    continuous[damper_idx] = np.float32(2.0 * cool_ratio - 1.0)
            else:
                if reheat_idx is not None:
                    continuous[reheat_idx] = np.float32(-1.0)
                if damper_idx is not None:
                    continuous[damper_idx] = np.float32(-1.0)
        return out


class ComposerV3Policy(PIDWaterResetPolicy):
    """3-Layer Modular Composer (A: Stage1 + B: WorstZone + C: Asymmetric Trim&Respond SP + HWS Cooling-Off)."""

    name = "composer_v3"

    def __init__(
        self,
        building_meta_data: Any,
        action_spec: Any,
        enable_zone_a: bool = True,
        enable_worstzone_b: bool = True,
        enable_trim_respond_c: bool = True,
        enable_hws_cooling_off_c: bool = True,
        enable_sat_guard_c: bool = True,
        wz_thresh_k: float = 1.5,
        wz_gain: float = 0.25,
        wz_cap_k: float = 0.40,
        sp_cool_base: float = 0.10,
        sp_cool_slope: float = 0.90,
        sp_heat_base: float = 0.20,
        sp_heat_slope: float = 0.80,
        **kwargs: Any,
    ) -> None:
        self.enable_zone_a = enable_zone_a
        self.enable_worstzone_b = enable_worstzone_b
        self.enable_trim_respond_c = enable_trim_respond_c
        self.enable_hws_cooling_off_c = enable_hws_cooling_off_c
        self.enable_sat_guard_c = enable_sat_guard_c
        self.wz_thresh_k = wz_thresh_k
        self.wz_gain = wz_gain
        self.wz_cap_k = wz_cap_k
        self.sp_cool_base = sp_cool_base
        self.sp_cool_slope = sp_cool_slope
        self.sp_heat_base = sp_heat_base
        self.sp_heat_slope = sp_heat_slope
        self._wz_prev: dict[str, tuple[str, int]] = {}

        super().__init__(building_meta_data, action_spec, **kwargs)
        self.zone_controller = CleanZoneController(building_meta_data, enabled=enable_zone_a)
        names = list(self.field_names)
        self._comfort_now_idx = names.index("comfort_mode_now") if "comfort_mode_now" in names else None

    def reset(self) -> None:
        super().reset()
        self._water_integral = 0.0
        if hasattr(self, "zone_controller"):
            self.zone_controller.reset()
        if hasattr(self, "_wz_prev"):
            self._wz_prev.clear()

    def _command_zones(self, continuous, zones, obs, low, high) -> None:
        if not self.enable_zone_a:
            return super()._command_zones(continuous, zones, obs, low, high)

    def _is_comfort_now(self, obs: np.ndarray) -> bool:
        if self._comfort_now_idx is not None:
            v = obs[self._comfort_now_idx]
            return bool(np.isfinite(v) and v >= 0.5)
        hour, day = self._get_hour_and_day(obs)
        return day < 5 and self.morning_start_hour <= hour < self.evening_start_hour

    def _ahu_error(self, obs: np.ndarray, ctrl, low: float, high: float) -> float:
        ahu_id = str(ctrl["ahu_id"])
        temps = []
        for _, obs_idx, _ in ctrl["zones"]:
            raw = obs[obs_idx]
            if not np.isfinite(raw):
                self._wz_prev.pop(ahu_id, None)
                return super()._ahu_error(obs, ctrl, low, high)
            temps.append(self._denormalize_zone_temp(raw))

        base_err = self._deadband_error(float(np.mean(temps)), low, high)
        if (not self.enable_worstzone_b) or (not self._is_comfort_now(obs)):
            self._wz_prev.pop(ahu_id, None)
            return base_err

        has_heat = False
        has_cool = False
        worst_vav = None
        worst_err = 0.0
        for (vav_id, _, _), t_k in zip(ctrl["zones"], temps):
            lo, hi = self._zone_band(obs, vav_id, low, high)
            err = self._deadband_error(t_k, lo, hi)
            if err > 0.0:
                has_heat = True
            elif err < 0.0:
                has_cool = True
            if abs(err) > abs(worst_err):
                worst_err = err
                worst_vav = vav_id

        if (has_heat and has_cool) or worst_vav is None or abs(worst_err) <= self.wz_thresh_k:
            self._wz_prev.pop(ahu_id, None)
            return base_err

        sign = 1 if worst_err > 0.0 else -1
        prev = self._wz_prev.get(ahu_id)
        self._wz_prev[ahu_id] = (worst_vav, sign)
        if prev != (worst_vav, sign):
            return base_err

        sig = min(self.wz_cap_k, self.wz_gain * (abs(worst_err) - self.wz_thresh_k)) * sign
        if base_err != 0.0 and (base_err * sig < 0.0 or abs(base_err) >= abs(sig)):
            return base_err
        return float(sig)

    def get_action(self, obs: np.ndarray) -> dict[str, np.ndarray]:
        if not (
            np.isfinite(obs[self.hod_sin_index])
            and np.isfinite(obs[self.hod_cos_index])
            and np.isfinite(obs[self.dow_sin_index])
            and np.isfinite(obs[self.dow_cos_index])
        ):
            self._wz_prev.clear()
            return {
                "continuous_action": np.full(self.n_continuous, -1.0, dtype=np.float32),
                "discrete_action": np.zeros(self.n_discrete, dtype=np.int32),
            }

        base_action = super().get_action(obs)
        out = self.zone_controller.adjust(obs, base_action)
        cont = out["continuous_action"]
        disc = out["discrete_action"]

        reheat_openings = []
        ahu_max_reheat: dict[str, float] = {}

        for ctrl in self.ahu_controllers:
            is_on = disc[ctrl["run_discrete_idx"]] == 1
            dampers = []
            r_list = []
            for _, _, act_map in ctrl["zones"]:
                d_idx = act_map.get("supply_air_damper_percentage_command")
                if d_idx is not None:
                    dampers.append(0.5 * (float(cont[d_idx]) + 1.0))
                r_idx = act_map.get("reheat_valve_percentage_command")
                if r_idx is not None:
                    rv = 0.5 * (float(cont[r_idx]) + 1.0)
                    r_list.append(rv)
                    reheat_openings.append(rv)
            ahu_max_reheat[str(ctrl["ahu_id"])] = max(r_list) if r_list else 0.0

            p_idx = ctrl.get("pressure_idx")
            if self.enable_trim_respond_c and is_on and p_idx is not None and dampers:
                max_d = max(dampers)
                if float(cont[ctrl["temp_idx"]]) > 0.0:
                    target_p = float(np.clip(self.sp_heat_base + self.sp_heat_slope * max_d, 0.10, 1.0))
                else:
                    target_p = float(np.clip(self.sp_cool_base + self.sp_cool_slope * max_d, 0.10, 1.0))
                base_p = 0.5 * (float(cont[p_idx]) + 1.0)
                cont[p_idx] = np.float32(2.0 * min(base_p, target_p) - 1.0)

            if self.enable_sat_guard_c and is_on:
                if float(cont[ctrl["temp_idx"]]) < -0.35 and ahu_max_reheat[str(ctrl["ahu_id"])] > 0.15:
                    cont[ctrl["temp_idx"]] = np.float32(-0.35)

        if self.enable_hws_cooling_off_c:
            max_reheat = max(reheat_openings) if reheat_openings else 0.0
            any_ahu_heating = any(
                disc[c["run_discrete_idx"]] == 1 and float(cont[c["temp_idx"]]) > 0.0
                for c in self.ahu_controllers
            )
            if (not any_ahu_heating) and max_reheat <= 0.02:
                if self.water_temp_idx is not None:
                    cont[self.water_temp_idx] = np.float32(-1.0)
                if self.water_pressure_idx is not None:
                    cont[self.water_pressure_idx] = np.float32(-1.0)
                if 0 <= self.water_discrete_idx < self.n_discrete:
                    disc[self.water_discrete_idx] = 0

        return out
