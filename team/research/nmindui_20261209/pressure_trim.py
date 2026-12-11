"""R04 pressure trim on nmindui's Apache-2.0 baseline via Team 3 R01.

See PROVENANCE.json for the upstream source and revision. Continuous pressure
tightening follows the Team 3 idea in ac3e07c. This AI-assisted implementation
preserves native airflow in every zone served by the same air handler.
"""

import math

import numpy as np

from .policy import Team3HeatBalancePolicy


def trim_pressure(
    pressure_pa: float,
    dampers: np.ndarray,
    *,
    floor_pa: float = Team3HeatBalancePolicy.PRESSURE_FLOOR,
) -> tuple[float, np.ndarray]:
    """Reduce pressure while preserving each damper's native airflow."""
    if not math.isfinite(pressure_pa) or pressure_pa < 0.0:
        raise ValueError("pressure_pa must be finite and nonnegative")
    if not math.isfinite(floor_pa) or floor_pa <= 0.0:
        raise ValueError("floor_pa must be finite and positive")
    result = np.array(dampers, dtype=float, copy=True)
    if result.ndim != 1 or not result.size:
        raise ValueError("dampers must be a nonempty one-dimensional array")
    if not np.all(np.isfinite(result) & (result >= 0.0) & (result <= 1.0)):
        raise ValueError("damper openings must be finite and in [0, 1]")

    pressure_pa = float(pressure_pa)
    if pressure_pa <= floor_pa:
        return pressure_pa, result

    maximum = float(result.max())
    new_pressure = float(max(floor_pa, pressure_pa * maximum**2))
    if new_pressure < pressure_pa:
        result *= math.sqrt(pressure_pa) / math.sqrt(new_pressure)
        # Roundoff can otherwise put the largest opening slightly above one.
        np.minimum(result, 1.0, out=result)
    return new_pressure, result


class Team3FlowPreservingPressurePolicy(Team3HeatBalancePolicy):
    """Apply R04 to the selected R01 plan for each running air handler."""

    name = "team3_flow_pressure_r04"

    def __init__(self, building_meta_data, action_spec=None, *, pressure_trim_enabled=True):
        self.pressure_trim_enabled = bool(pressure_trim_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.on_plans = 0
        self.eligible_plans = 0
        self.trimmed_plans = 0
        self.modeled_fan_Wh_before = 0.0
        self.modeled_fan_Wh_after = 0.0
        self.max_flow_relative_error = 0.0

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        plan = super()._dispatch(
            group, temp, low, high, load, mass, outside, water, max_flow, engaged
        )
        return self._trim_selected_plan(plan, max_flow)

    def _trim_selected_plan(self, plan, max_flow):
        """Apply the frozen R04 post-selection action and diagnostic accounting."""
        if not self.pressure_trim_enabled or not plan["run"]:
            return plan

        self.on_plans += 1
        pressure, dampers = plan["pressure"], plan["damper"]
        flow = dampers * max_flow * math.sqrt(pressure / self.DESIGN_PRESSURE)
        # Intake handles the whole flow. Exhaust handles the outside air share.
        fan_wh_per_flow_pa = (
            (2.0 - plan["recirc"]) * self.STEP_SECONDS / (3600.0 * self.FAN_EFFICIENCY)
        )
        old_fan_wh = float(flow.sum()) * pressure * fan_wh_per_flow_pa
        self.modeled_fan_Wh_before += old_fan_wh

        if pressure <= self.PRESSURE_FLOOR or dampers.max() >= 1.0:
            self.modeled_fan_Wh_after += old_fan_wh
            return plan

        self.eligible_plans += 1
        new_pressure, new_dampers = trim_pressure(pressure, dampers, floor_pa=self.PRESSURE_FLOOR)
        if new_pressure >= pressure:
            self.modeled_fan_Wh_after += old_fan_wh
            return plan

        self.trimmed_plans += 1
        new_flow = new_dampers * max_flow * math.sqrt(new_pressure / self.DESIGN_PRESSURE)
        self.modeled_fan_Wh_after += float(new_flow.sum()) * new_pressure * fan_wh_per_flow_pa
        relative_error = np.divide(
            np.abs(new_flow - flow), flow, out=np.zeros_like(flow), where=flow > 0.0
        )
        self.max_flow_relative_error = max(self.max_flow_relative_error, float(relative_error.max()))
        return {**plan, "pressure": new_pressure, "damper": new_dampers}

    def experiment_diagnostics(self):
        """Report native-plan airflow and uncapped modeled fan Wh when enabled."""
        return {
            **super().experiment_diagnostics(),
            "on_plans": self.on_plans,
            "eligible_plans": self.eligible_plans,
            "trimmed_plans": self.trimmed_plans,
            "modeled_fan_Wh_before": self.modeled_fan_Wh_before,
            "modeled_fan_Wh_after": self.modeled_fan_Wh_after,
            "max_flow_relative_error": self.max_flow_relative_error,
        }
