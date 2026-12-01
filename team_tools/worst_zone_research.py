"""Prototype based on Stage1 e2c9ae5 and the starter kit's pid_worst idea."""
import math


def WorstZoneStage1(stage1, *, threshold=1.5, cap=0.40):
    """Keep Stage1 as the parent engine and adjust only its AHU demand input."""
    class GuardedStage1(stage1):
        def __init__(self, building_meta_data, action_spec):
            super().__init__(building_meta_data, action_spec)
            fields = list(self.field_names)
            self._comfort_now_index = (
                fields.index("comfort_mode_now") if "comfort_mode_now" in fields else None
            )

        def reset(self):
            super().reset()
            self._pending = {}
            self.guard_interventions = 0

        def _ahu_error(self, obs, ctrl, low, high):
            mean_error = super()._ahu_error(obs, ctrl, low, high)
            ahu = ctrl["run_discrete_idx"]
            pending = self._pending.pop(ahu, None)
            index = self._comfort_now_index
            if index is None or obs[index] != 1.0 or ctrl["pressure_idx"] is None:
                return mean_error

            temperatures = [
                self._denormalize_zone_temp(obs[index])
                for _, index, _ in ctrl["zones"]
            ]
            if not all(map(math.isfinite, temperatures)):
                return mean_error
            errors = [self._deadband_error(temp, low, high) for temp in temperatures]
            worst = max(range(len(errors)), key=lambda index: abs(errors[index]))
            error = errors[worst]
            if abs(error) <= threshold:
                return mean_error

            direction = 1 if error > 0 else -1
            zone, _, actions = ctrl["zones"][worst]
            if "supply_air_damper_percentage_command" not in actions:
                return mean_error
            if direction > 0 and (
                "reheat_valve_percentage_command" not in actions
                or self.water_temp_idx is None
                or self.water_pressure_idx is None
            ):
                return mean_error
            if mean_error * direction < 0 or any(e * direction < -1.0 for e in errors):
                return mean_error

            self._pending[ahu] = (zone, direction)
            request = min(cap, 0.25 * (abs(error) - threshold))
            if pending == (zone, direction) and request > abs(mean_error):
                self.guard_interventions += 1
                return direction * request
            return mean_error

    return GuardedStage1
