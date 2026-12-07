"""Opt-in B05 cooling experiment on the provisional PID-water baseline."""
from dataclasses import dataclass

import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from smart_buildings.smart_control.environment.environment import is_discrete_setpoint
from team_tools.prestart_readiness import HORIZON_STEPS, SOON_STEPS


@dataclass(frozen=True)
class CoolingSlots:
    run: int
    supply_temperature: int
    pressure: int
    zone_temperatures: tuple[int, ...]
    reheat: tuple[int, ...]


class PIDWaterPrecoolResearchPolicy(PIDWaterResetPolicy):
    """Research wrapper. The caller verifies minimum airflow for its fixture."""

    def __init__(
        self, building_meta_data, action_spec, *, enabled=False, verified_minimum_airflow=False, action_names=()
    ):
        super().__init__(building_meta_data, action_spec)
        self.enabled = enabled
        self.verified_minimum_airflow = verified_minimum_airflow
        self._clock_indices = tuple(
            self.field_names.index(name)
            for name in ("comfort_mode_now", "comfort_mode_soon")
            if self.field_names.count(name) == 1
        )
        self._cooling_slots = self._compatible_slots(action_names)

    def _compatible_slots(self, action_names):
        normalizers = self.metadata.get("action_normalization_metadata", {})
        run_fields = [field.removeprefix("ahs_") for field in action_names if is_discrete_setpoint(field)]
        continuous_fields = [field.removeprefix("ahs_") for field in action_names if not is_discrete_setpoint(field)]
        if (len(run_fields) != self.n_discrete or len(continuous_fields) != self.n_continuous
                or len(set(run_fields + continuous_fields)) != len(action_names)):
            return ()
        reheat_normalizer = normalizers.get("reheat_valve_percentage_command", {})
        if reheat_normalizer.get("min_native_value") != 0 or reheat_normalizer.get("min_normalized_value") != -1:
            return ()
        heat_limit, cool_limit = self.comfort_temp_window
        if not np.isfinite([heat_limit, cool_limit]).all() or heat_limit >= cool_limit:
            return ()

        groups = []
        for mapping in self.ahu_controllers:
            ahu = mapping["ahu_id"]
            run, temp, pressure = (
                mapping[field] for field in ("run_discrete_idx", "temp_idx", "pressure_idx")
            )
            if not (0 <= run < min(len(run_fields), self.n_discrete) and run != self.water_discrete_idx):
                continue
            if run_fields[run] != f"{ahu}_supervisor_run_command":
                continue
            if pressure is None or not (0 <= temp < self.n_continuous and 0 <= pressure < self.n_continuous):
                continue
            supply_field = f"{ahu}_supply_air_temperature_setpoint"
            pressure_field = f"{ahu}_supply_air_static_pressure_setpoint"
            if continuous_fields[temp] != supply_field or continuous_fields[pressure] != pressure_field:
                continue
            supply = normalizers.get(supply_field, {})
            minimum = supply.get("min_native_value", np.nan)
            if supply.get("min_normalized_value") != -1 or not (0 < minimum < heat_limit):
                continue
            expected = {room.replace("room_", "VAV_") for room in self.ahu_zone_assignments[ahu]}
            zones = mapping["zones"]
            if not zones or len(zones) != len(expected) or {vav for vav, _, _ in zones} != expected:
                continue
            reheat = tuple(indices.get("reheat_valve_percentage_command", -1) for _, _, indices in zones)
            if not all(0 <= i < self.n_continuous for i in reheat):
                continue
            if any(
                continuous_fields[slot] != f"{vav}_reheat_valve_percentage_command"
                for (vav, _, _), slot in zip(zones, reheat, strict=True)
            ):
                continue
            groups.append(CoolingSlots(run, temp, pressure, tuple(i for _, i, _ in zones), reheat))
        return tuple(groups)

    def reset(self):
        super().reset()
        self._clear_schedule()

    def _clear_schedule(self):
        self._previous_soon = None
        self._lead_age = None

    def _in_prestart_window(self, obs):
        if len(self._clock_indices) != 2 or obs.shape != (len(self.field_names),):
            self._clear_schedule()
            return False
        now, soon = obs[list(self._clock_indices)]
        if now not in (0, 1) or soon not in (0, 1):
            self._clear_schedule()
            return False
        if now or not soon:
            self._lead_age = None
        elif self._previous_soon == 0:
            self._lead_age = 0
        elif self._lead_age is not None:
            self._lead_age += 1
        self._previous_soon = soon
        return self._lead_age is not None and SOON_STEPS - HORIZON_STEPS <= self._lead_age < SOON_STEPS

    def get_action(self, obs):
        return self.adjust(obs, super().get_action(obs))

    def adjust(self, obs, base_action):
        """Apply the research rule once per observation, preserving the input action."""
        if not self.enabled or not self.verified_minimum_airflow:
            self._clear_schedule()
            return base_action
        if not self._in_prestart_window(obs):
            return base_action
        continuous = base_action["continuous_action"]
        discrete = base_action["discrete_action"]
        if (
            continuous.shape != (self.n_continuous,) or continuous.dtype != np.float32
            or not np.isfinite(continuous).all() or (np.abs(continuous) > 1).any()
            or discrete.shape != (self.n_discrete,) or discrete.dtype != np.int32
            or not np.isin(discrete, (0, 1)).all()
        ):
            return base_action

        heat_limit, cool_limit = self.comfort_temp_window
        starts = []
        for slots in self._cooling_slots:
            if discrete[slots.run] or continuous[slots.supply_temperature] != -1 or continuous[slots.pressure] != -1:
                continue
            if not np.all(continuous[list(slots.reheat)] == -1):
                continue
            zone_kelvin = self._denormalize_zone_temp(obs[list(slots.zone_temperatures)].astype(float))
            if np.isfinite(zone_kelvin).all() and zone_kelvin.min() >= heat_limit and zone_kelvin.mean() > cool_limit:
                starts.append(slots.run)
        if not starts:
            return base_action
        updated = discrete.copy()
        updated[starts] = 1
        return {**base_action, "continuous_action": continuous.copy(), "discrete_action": updated}
