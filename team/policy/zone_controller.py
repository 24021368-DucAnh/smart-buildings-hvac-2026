"""Module điều khiển cấp phòng (Zone & VAV Continuous Controller) — Thành viên A.

Tuân thủ hợp đồng giao tiếp của nhóm:
    adjust(obs, action, ctx) -> dict
Chỉ can thiệp vào các chỉ số van phòng (damper và reheat valve).
Tuyệt đối không can thiệp vào discrete action hoặc các thiết bị cấp tổng (AHU/HWS).
"""

from collections.abc import Mapping
import re
from typing import Any

import numpy as np


class ZoneController:
    """Bộ điều khiển vi mô cho từng phòng (Zone/VAV)."""

    SUPPLY_AIR_MIN_K = 285.0
    SUPPLY_AIR_MAX_K = 305.0
    STATIC_PRESSURE_MAX_PA = 2000.0
    MIN_STATIC_PRESSURE_PA = 200.0
    MAX_RECIRCULATION = 0.7

    def __init__(
        self,
        building_meta_data: Mapping[str, Any],
        zone_damper_full_k: float = 2.0, 
        zone_reheat_full_k: float = 1.0,
        max_heating_damper: float = 0.35,
        heating_damper_start_k: float = 1.0,
        # Tốc độ tích lũy
        ki: float = 0.05,
        # Tích phân limit
        integral_limit: float = 2.0,
        # Tốc độ tích phân giảm
        integral_decay: float = 0.85,
        # Công tắc bật/tắt module A (flag-off identity)
        enabled: bool = True,

    ) -> None:
        """Khởi tạo một lần cho mỗi tòa nhà.
        
        Args:
            building_meta_data: Metadata của tòa nhà nhận từ môi trường.
            zone_damper_full_k: Độ lệch nhiệt độ (Kelvin) để van gió mở 100%.
            enabled: Bật/tắt can thiệp của module A; khi False trả về bản sao y nguyên action đầu vào.
        """
        self.metadata = building_meta_data
        self.zone_damper_full_k = zone_damper_full_k
        self.zone_reheat_full_k = zone_reheat_full_k
        self.max_heating_damper = max_heating_damper
        self.heating_damper_start_k = heating_damper_start_k
        self.integral_decay = integral_decay
        self.integral_limit = integral_limit
        self.ki = ki
        self.enabled = bool(enabled)
        
        # 1. Cửa sổ nhiệt độ tiện nghi và tiết kiệm
        self.comfort_temp_window = building_meta_data["comfort_temp_window"]
        self.eco_temp_window = building_meta_data["eco_temp_window"]
        self.morning_start_hour = building_meta_data["morning_start_hour"]
        self.evening_start_hour = building_meta_data["evening_start_hour"]
        # 2. Thông tin giải chuẩn hóa nhiệt độ phòng
        norm_meta = building_meta_data["observation_normalization_metadata"]
        self.temp_mean = norm_meta["zone_air_temperature_sensor"]["sample_mean"]
        self.temp_std = norm_meta["zone_air_temperature_sensor"]["sample_std"]

        # 3. Chỉ số thời gian (giờ trong ngày, ngày trong tuần) và các cảm biến dùng chung
        field_names = building_meta_data["observation_field_names"]
        field_to_idx = {name: i for i, name in enumerate(field_names)}
        self.hod_sin_idx = field_to_idx["hod_sin_000"]
        self.hod_cos_idx = field_to_idx["hod_cos_000"]
        self.dow_sin_idx = field_to_idx["dow_sin_000"]
        self.dow_cos_idx = field_to_idx["dow_cos_000"]
        # comfort_now_idx = 1.0 nếu đang trong giờ làm việc
        # comfort_now_idx = 0.0 nếu ngoài giờ
        self.comfort_now_idx = field_to_idx.get("comfort_mode_now")
        # comfort_mode_soon = 1.0 nếu 60 phút nữa bắt đầu ca
        self.comfort_soon_idx = field_to_idx.get("comfort_mode_soon")
        # Cảm biến nhiệt độ nước nóng cấp của hệ HWS
        self.water_temp_idx = field_to_idx.get("hws_supply_water_temperature_sensor")

        # Chỉ số lệnh điều khiển máy tổng AHU (chỉ đọc từ action, không ghi đè)
        temp_indices = list(building_meta_data.get("temp_indices", []))
        pressure_indices = list(building_meta_data.get("pressure_indices", []))
        recirculation_indices = list(building_meta_data.get("recirculation_indices", []))

        ahu_assignments = building_meta_data.get("ahu_zone_assignments", {})
        ahu_ids = sorted(ahu_assignments.keys(), key=self._numeric_suffix)
        n_ahu = min(len(ahu_ids), len(temp_indices)) if temp_indices else len(ahu_ids)

        self.ahu_info: dict[str, dict[str, Any]] = {}
        for i, ahu_id in enumerate(ahu_ids[:n_ahu]):
            self.ahu_info[ahu_id] = {
                "run_discrete_idx": i,
                "temp_idx": temp_indices[i] if i < len(temp_indices) else None,
                "pressure_idx": pressure_indices[i] if i < len(pressure_indices) else None,
                "recirc_idx": recirculation_indices[i] if i < len(recirculation_indices) else None,
                "sup_obs_idx": field_to_idx.get(f"ahs_{ahu_id}_supply_air_temperature_sensor"),
                "out_idx": field_to_idx.get(f"ahs_{ahu_id}_outside_air_temperature_sensor"),
                "pres_obs_idx": field_to_idx.get(f"ahs_{ahu_id}_supply_air_static_pressure_sensor"),
                "zone_obs_indices": [],
            }

        vav_to_ahu: dict[str, str] = {}
        for ahu_id, rooms in ahu_assignments.items():
            for room in rooms:
                vav_key = room.replace("room_", "VAV_")
                vav_to_ahu[vav_key] = ahu_id

        # 4. Ánh xạ từng phòng: (tên_vav, chỉ_số_obs, chỉ_số_damper, chỉ_số_reheat, heat_sp_idx, cool_sp_idx)
        self.zones: list[tuple[str, int, int | None, int | None, int | None, int | None]] = []
        self.zone_to_ahu: dict[str, str] = {}
        self.zone_ahu_sensors: dict[str, tuple[int | None, int | None, int | None]] = {}
        self.zone_prev_temps: dict[str, float | None] = {}
        self.zone_integrals: dict[str, float] = {}
        self.last_ahu_states: dict[str, dict[str, Any]] = {}
        self.last_water_temp: float | None = None

        zone_action_indices = building_meta_data["zone_action_indices"]
        zone_temp_field_index = {
            name: i
            for i, name in enumerate(field_names)
            if "zone_air_temperature" in name
        }

        for vav_id, actions in zone_action_indices.items():
            temp_field = f"{vav_id}_zone_air_temperature_sensor"
            if temp_field in zone_temp_field_index:
                obs_idx = zone_temp_field_index[temp_field]
                damper_idx = actions.get("supply_air_damper_percentage_command")
                reheat_idx = actions.get("reheat_valve_percentage_command")

                # Lưu vị trí 2 cảm biến setpoint của từng phòng để đọc trực tiếp từ obs
                heat_sp_field = f"{vav_id}_zone_air_heating_temperature_setpoint_sensor"
                cool_sp_field = f"{vav_id}_zone_air_cooling_temperature_setpoint_sensor"
                heat_sp_idx = field_to_idx.get(heat_sp_field)
                cool_sp_idx = field_to_idx.get(cool_sp_field)

                self.zones.append((vav_id, obs_idx, damper_idx, reheat_idx, heat_sp_idx, cool_sp_idx))
                ahu_id = vav_to_ahu.get(vav_id)
                if ahu_id is not None:
                    if ahu_id in self.ahu_info:
                        self.zone_to_ahu[vav_id] = ahu_id
                        self.ahu_info[ahu_id]["zone_obs_indices"].append(obs_idx)
                    sup_idx = field_to_idx.get(f"ahs_{ahu_id}_supply_air_temperature_sensor")
                    out_idx = field_to_idx.get(f"ahs_{ahu_id}_outside_air_temperature_sensor")
                    pres_idx = field_to_idx.get(f"ahs_{ahu_id}_supply_air_static_pressure_sensor")
                else:
                    sup_idx = None
                    out_idx = None
                    pres_idx = None

                self.zone_ahu_sensors[vav_id] = (sup_idx, out_idx, pres_idx)

        self.reset()

    @staticmethod
    def _numeric_suffix(name: str) -> int:
        match = re.search(r"(\d+)", name)
        return int(match.group(1)) if match else 0

    def reset(self) -> None:
        """Đặt lại toàn bộ trạng thái nội bộ theo thời gian cho đợt mô phỏng mới."""
        self.zone_integrals = {vav_id: 0.0 for vav_id, *_ in self.zones}
        self.zone_prev_temps = {vav_id: None for vav_id, *_ in self.zones}
        self.last_ahu_states = {}
        self.last_water_temp = None

    def _compute_ahu_states(
        self,
        obs: np.ndarray,
        action: Mapping[str, Any],
    ) -> dict[str, dict[str, Any]]:
        """Đọc lệnh máy tổng của bước hiện tại từ action và tính khí cấp thực tế."""
        discrete = action.get("discrete_action")
        continuous = action.get("continuous_action")
        states: dict[str, dict[str, Any]] = {}

        for ahu_id, info in self.ahu_info.items():
            run_idx = info["run_discrete_idx"]
            if discrete is not None and run_idx < len(discrete):
                ahu_on = bool(discrete[run_idx] > 0)
            else:
                ahu_on = True

            zone_obs = info["zone_obs_indices"]
            if zone_obs:
                t_return = float(
                    np.mean([self._denormalize_temp(float(obs[idx])) for idx in zone_obs])
                )
            else:
                t_return = 295.0

            out_idx = info["out_idx"]
            if out_idx is not None and np.isfinite(obs[out_idx]):
                t_outside = float(obs[out_idx])
            else:
                t_outside = t_return

            pressure_idx = info["pressure_idx"]
            pres_obs_idx = info["pres_obs_idx"]
            if not ahu_on:
                p_static = 0.0
            elif (
                pressure_idx is not None
                and continuous is not None
                and pressure_idx < len(continuous)
            ):
                p_cmd = float(np.clip(continuous[pressure_idx], -1.0, 1.0))
                p_static = max(
                    self.MIN_STATIC_PRESSURE_PA,
                    (p_cmd + 1.0) * 0.5 * self.STATIC_PRESSURE_MAX_PA,
                )
            elif pres_obs_idx is not None and np.isfinite(obs[pres_obs_idx]):
                p_static = float(obs[pres_obs_idx])
            else:
                p_static = 1000.0

            recirc_idx = info["recirc_idx"]
            if (
                recirc_idx is not None
                and continuous is not None
                and recirc_idx < len(continuous)
            ):
                r_cmd = float(np.clip(continuous[recirc_idx], -1.0, 1.0))
                recirc = min(self.MAX_RECIRCULATION, (r_cmd + 1.0) * 0.5)
            else:
                recirc = self.MAX_RECIRCULATION

            t_mixed = recirc * t_return + (1.0 - recirc) * t_outside

            temp_idx = info["temp_idx"]
            if (
                temp_idx is not None
                and continuous is not None
                and temp_idx < len(continuous)
            ):
                t_cmd = float(np.clip(continuous[temp_idx], -1.0, 1.0))
                t_sup_sp = self.SUPPLY_AIR_MIN_K + (t_cmd + 1.0) * 0.5 * (
                    self.SUPPLY_AIR_MAX_K - self.SUPPLY_AIR_MIN_K
                )
            else:
                t_sup_sp = t_mixed

            t_supply_actual = min(t_mixed, t_sup_sp) if ahu_on else t_mixed
            states[ahu_id] = {
                "ahu_on": ahu_on,
                "p_static": p_static,
                "t_return": t_return,
                "t_outside": t_outside,
                "recirc": recirc,
                "t_mixed": t_mixed,
                "t_sup_sp": t_sup_sp,
                "t_supply_actual": t_supply_actual,
            }

        return states

    def _denormalize_temp(self, normalized_val: float) -> float:
        """Đưa giá trị nhiệt độ quan sát về độ Kelvin thực tế."""
        return normalized_val * self.temp_std + self.temp_mean

    def _get_target_band(self, obs: np.ndarray) -> tuple[float, float]:
        """Xác định ngưỡng nhiệt độ [low, high] dựa vào giờ làm việc hay giờ nghỉ."""
        angle_h = np.arctan2(obs[self.hod_sin_idx], obs[self.hod_cos_idx])
        if angle_h < 0:
            angle_h += 2 * np.pi
        hour = int(np.floor(24 * angle_h / (2 * np.pi)))

        angle_d = np.arctan2(obs[self.dow_sin_idx], obs[self.dow_cos_idx])
        if angle_d < 0:
            angle_d += 2 * np.pi
        day = int(np.floor(7 * angle_d / (2 * np.pi)))

        is_weekday = day < 5
        is_work_hour = self.morning_start_hour <= hour < self.evening_start_hour

        if is_weekday and is_work_hour:
            return self.comfort_temp_window
        return self.eco_temp_window

    def adjust(
        self,
        obs: np.ndarray,
        action: dict[str, np.ndarray],
        ctx: dict[str, Any] | None = None,
    ) -> dict[str, np.ndarray]:
        """Can thiệp và cập nhật vị trí van phòng vào action.
        
        Args:
            obs: Vector quan sát hiện tại của tòa nhà.
            action: Dict chứa 'continuous_action' và 'discrete_action' từ base.
            ctx: Ngữ cảnh tùy chọn mở rộng.
            
        Returns:
            Dict action đã được cập nhật vùng van phòng của A.
        """
        # Luôn copy action đầu vào để đảm bảo không sửa tại chỗ (no-input-mutation)
        out_action: dict[str, np.ndarray] = {
            key: value.copy() if isinstance(value, np.ndarray) else value
            for key, value in action.items()
        }
        is_enabled = self.enabled
        if ctx is not None and "enable_a" in ctx:
            is_enabled = bool(ctx["enable_a"])
        if not is_enabled:
            return out_action

        continuous = out_action["continuous_action"]
        ahu_states = self._compute_ahu_states(obs, out_action)
        self.last_ahu_states = ahu_states
        if self.water_temp_idx is not None and np.isfinite(obs[self.water_temp_idx]):
            self.last_water_temp = float(obs[self.water_temp_idx])
        else:
            self.last_water_temp = None

        low_default, high_default = self._get_target_band(obs)
        # Check chuẩn bị vào ca
        is_preconditioning = (
            self.comfort_now_idx is not None
            and self.comfort_soon_idx is not None
            # Chuẩn bị vào ca
            and obs[self.comfort_now_idx] < 0.5
            # Trước ca làm việc 60 phút
            and obs[self.comfort_soon_idx] >= 0.5
        )
        reheat_full_k = max(1e-6, float(self.zone_reheat_full_k))
        damper_full_k = max(1e-6, float(self.zone_damper_full_k))

        for vav_id, obs_idx, damper_idx, reheat_idx, heat_sp_idx, cool_sp_idx in self.zones:
            # Giải chuẩn hóa nhiệt độ
            temp_k = self._denormalize_temp(float(obs[obs_idx]))

            ahu_id = self.zone_to_ahu.get(vav_id)
            ahu_state = ahu_states.get(ahu_id) if ahu_id is not None else None
            ahu_on = ahu_state["ahu_on"] if ahu_state is not None else True

            if not ahu_on:
                if reheat_idx is not None:
                    continuous[reheat_idx] = -1.0
                if damper_idx is not None:
                    continuous[damper_idx] = -1.0
                self.zone_integrals[vav_id] *= self.integral_decay
                self.zone_prev_temps[vav_id] = temp_k
                continue

            # Lấy setpoint nếu cảm biến đo được, không thì lấy default
            low = float(obs[heat_sp_idx]) if heat_sp_idx is not None else low_default
            high = float(obs[cool_sp_idx]) if cool_sp_idx is not None else high_default
            if not (np.isfinite(low) and np.isfinite(high) and low < high):
                low, high = low_default, high_default
            # Đón đầu chỉ nâng sàn sưởi, giữ nguyên trần làm mát ban đêm để tránh làm lạnh sớm
            if is_preconditioning:
                comfort_low = float(self.comfort_temp_window[0])
                if np.isfinite(comfort_low) and comfort_low < high:
                    low = max(low, comfort_low)

            # Tính sai số nhiệt độ:
            error_heat = max(0.0, low - temp_k)
            error_cool = max(0.0, temp_k - high)

            # Dương khi đang lạnh, âm khi đang nóng, bằng 0 khi trong dải
            signed_error = error_heat - error_cool
            # Lấy tích phân hiện tại
            integral = self.zone_integrals[vav_id]
            # Nếu trong dải tiện nghi: xả dần tích phân
            if signed_error == 0.0:
                integral *= self.integral_decay
            # Nếu integral ngược dấu với signed_error (đổi pha, reset rồi tích lũy lại)
            elif integral * signed_error < 0.0:
                integral = self.ki * signed_error
            # Ngược lại cùng dấu với signed_error (tiếp tục tích lũy)
            else:
                integral += self.ki * signed_error
            # Chặn biên anti-windup
            integral = float(np.clip(integral, -self.integral_limit, self.integral_limit))
            self.zone_integrals[vav_id] = integral

            # Tính sai số hiệu dụng sau khi cộng tích phân
            effort_heat = error_heat + max(0.0, integral)
            effort_cool = error_cool + max(0.0, -integral)

            # Điều khiển 2 van
            # Nếu đang bị lạnh
            if error_heat > 0:
                if reheat_idx is not None:
                    heat_ratio = min(1.0, effort_heat / reheat_full_k)
                    continuous[reheat_idx] = float(np.clip(2.0 * heat_ratio - 1.0, -1.0, 1.0))
                if damper_idx is not None:
                    if effort_heat <= self.heating_damper_start_k:
                        heat_damper_ratio = 0.0
                    else:
                        extra_cold = max(0.0, effort_heat - self.heating_damper_start_k)
                        heat_damper_ratio = min(
                            self.max_heating_damper,
                            (extra_cold / damper_full_k) * self.max_heating_damper,
                        )
                    continuous[damper_idx] = float(np.clip(2.0 * heat_damper_ratio - 1.0, -1.0, 1.0))

            # Nếu đang nóng
            elif error_cool > 0:
                if reheat_idx is not None:
                    continuous[reheat_idx] = -1.0
                if damper_idx is not None:
                    cool_ratio = min(1.0, effort_cool / damper_full_k)
                    continuous[damper_idx] = float(np.clip(2.0 * cool_ratio - 1.0, -1.0, 1.0))
            else:
                if reheat_idx is not None:
                    continuous[reheat_idx] = -1.0
                if damper_idx is not None:
                    continuous[damper_idx] = -1.0

            self.zone_prev_temps[vav_id] = temp_k
        return out_action
