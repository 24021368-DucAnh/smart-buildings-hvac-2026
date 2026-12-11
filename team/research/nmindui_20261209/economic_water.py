"""R11: steady pump/boiler loss minimization with an upward active reset.

Published simulator equations provide the surrogate, without runtime simulator
access. The surrogate omits tank charging and future demand; measured closed-loop
results decide whether the reset is useful. Team 3, AI-assisted.
"""

import math

import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy


TANK_UA_W_PER_K = 4.0 * math.pi / (math.log(0.56 / 0.5) / 0.067 + 1.0 / (5.6 * 0.56))
PUMP_EFFICIENCY = 0.98
WATER_VOLUMETRIC_CAPACITY = 4180.0 * 1000.0
COIL_WK = Team3FlowPreservingPressurePolicy.COIL_WK


def pump_power_at_temperature(temperature, heat, supply):
    lift = temperature - supply
    pressure = 1.03 * float(np.max(heat / (COIL_WK * lift))) ** 2
    volume = float(np.sum(heat / (WATER_VOLUMETRIC_CAPACITY * lift)))
    return 1e5 * pressure * volume / PUMP_EFFICIENCY


def economic_water_target(heat, supply, lower, upper, electric_weight):
    """Minimize a convex steady-state power proxy over a feasible interval."""
    heat, supply = np.asarray(heat, dtype=float), np.asarray(supply, dtype=float)
    if (heat.ndim != 1 or heat.shape != supply.shape or heat.size == 0
            or not np.isfinite(heat).all() or not np.isfinite(supply).all()
            or np.any(heat < 0) or not math.isfinite(lower + upper + electric_weight)
            or lower > upper or electric_weight <= 0 or np.any(supply >= lower)):
        raise ValueError("invalid heat, supply or target interval")
    if not np.any(heat > 1.0) or lower == upper:
        return float(lower)
    # Feasibility is independent of the optimizer: pressure must stay <=20 bar.
    feasible = float(np.max(supply + heat * math.sqrt(1.03) / (COIL_WK * math.sqrt(20.0))))
    left, right = min(upper, max(lower, feasible)), upper

    def objective(temperature):
        return (electric_weight * pump_power_at_temperature(temperature, heat, supply)
                + TANK_UA_W_PER_K * (temperature - lower))

    ratio = (math.sqrt(5.0) - 1.0) / 2.0
    x, y = right - ratio * (right-left), left + ratio * (right-left)
    fx, fy = objective(x), objective(y)
    for _ in range(28):
        if fx < fy:
            right, y, fy = y, x, fx
            x = right - ratio * (right-left)
            fx = objective(x)
        else:
            left, x, fx = x, y, fy
            y = left + ratio * (right-left)
            fy = objective(y)
    choices = (min(upper, max(lower, feasible)), upper, (left+right)/2.0)
    return float(min(choices, key=objective))


class Team3EconomicWaterPolicy(Team3FlowPreservingPressurePolicy):
    name = "team3_economic_water_r11"

    def __init__(self, building_meta_data, action_spec=None, *, economic_water_enabled=True):
        self.economic_water_enabled = bool(economic_water_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.economic_water_target_K = self.HOT_WATER_ACTIVE
        self.economic_water_changed_steps = 0
        self.economic_water_proxy_saved_W_steps = 0.0

    def _decide(self, obs):
        action = super()._decide(obs)
        if not self.economic_water_enabled or not self.water_slot:
            return action
        lower = self.HOT_WATER_IDLE
        if self.heat_clock < 24:
            lower = self.HOT_WATER_BOOST if self.k-1 < self.boost_until else self.HOT_WATER_ACTIVE
        if self.heat_clock >= 24:
            self.economic_water_target_K = lower
            return action
        heat, supply = self.applied[-1][2], self.applied[-1][1]
        active = heat > 1.0
        recommended = lower
        if np.any(active):
            recommended = economic_water_target(heat[active], supply[active], lower,
                                                self.HOT_WATER_BOOST, self.ELECTRIC_WEIGHT)
        # Retain the highest reset until R04's existing two-hour idle timeout.
        self.economic_water_target_K = max(lower, recommended, self.economic_water_target_K)
        target = min(self.HOT_WATER_BOOST, self.economic_water_target_K)
        if target > lower + 1e-4:
            self.economic_water_changed_steps += 1
            if np.any(active):
                self.economic_water_proxy_saved_W_steps += (
                    self.ELECTRIC_WEIGHT * (
                        pump_power_at_temperature(lower, heat[active], supply[active])
                        - pump_power_at_temperature(target, heat[active], supply[active]))
                    - TANK_UA_W_PER_K * (target-lower))
        action["continuous_action"][self.water_slot[0]] = self._encode(
            "supply_water_temperature_setpoint", target, 310.0, 350.0)
        return action

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                "economic_water_changed_steps": self.economic_water_changed_steps,
                "economic_water_proxy_saved_W_steps": self.economic_water_proxy_saved_W_steps,
                "economic_water_target_K": self.economic_water_target_K}
