"""Demand-based water temperature reset on the R04 controller.

Uses published coil equations and a pressure reference, with gradual downward
reset. AI-assisted Team 3 experiment; performance requires paired evaluation.
"""

import math

import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy


class Team3DemandWaterPolicy(Team3FlowPreservingPressurePolicy):
    name = "team3_demand_water_r07"
    WATER_PRESSURE_REFERENCE = 9.0  # bar
    WATER_TEMPERATURE_RESERVE = 0.5  # K
    WATER_RESET_DOWN_STEP = 0.5  # K per five-minute decision

    def __init__(self, building_meta_data, action_spec=None, *, water_reset_enabled=True):
        self.water_reset_enabled = bool(water_reset_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.water_target = self.HOT_WATER_ACTIVE
        self.required_water_temperature = self.HOT_WATER_IDLE
        self.water_heat_requested = False
        self.water_reset_steps = 0
        self.water_saturated_steps = 0
        self.water_discharge_limited_plans = 0
        self.water_target_sum_K = 0.0

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        plan = super()._dispatch(group, temp, low, high, load, mass, outside,
                                 water, max_flow, engaged)
        if self.water_reset_enabled and plan["run"]:
            conductance = plan["conductance"]
            supply = plan["supply"]
            pull = load + self.coupling[group] * mass
            need = ((low - temp) / self.gain[group]
                    + self.coupling[group] * low - pull)
            # Retain unmet duty before the current-water capacity clip.
            required_heat = np.maximum(need + conductance * (low - supply), 0.0)
            # Extra water temperature cannot overcome the terminal discharge cap.
            discharge_capacity = conductance * np.maximum(self.DISCHARGE_LIMIT - supply, 0.0)
            self.water_discharge_limited_plans += int(np.any(required_heat > discharge_capacity + 1.0))
            required_heat = np.minimum(required_heat, discharge_capacity)
            heating = required_heat > 1.0
            if np.any(heating):
                self.water_heat_requested = True
                heat, entering = required_heat[heating], supply[heating]
                pressure_lift = heat * math.sqrt(1.03) / (
                    self.COIL_WK * math.sqrt(self.WATER_PRESSURE_REFERENCE))
                # The 310 K water floor already exceeds the 308.15 K discharge cap.
                required = np.max(entering + pressure_lift)
                self.required_water_temperature = max(
                    self.required_water_temperature,
                    float(required) + self.WATER_TEMPERATURE_RESERVE,
                )
        return plan

    def _decide(self, obs):
        self.required_water_temperature = self.HOT_WATER_IDLE
        self.water_heat_requested = False
        action = super()._decide(obs)
        if not self.water_reset_enabled or not self.water_slot:
            return action
        requested = float(np.clip(self.required_water_temperature,
                                  self.HOT_WATER_IDLE, self.HOT_WATER_BOOST))
        self.water_target = (
            max(requested, self.water_target - self.WATER_RESET_DOWN_STEP)
            if self.water_heat_requested else self.HOT_WATER_IDLE
        )
        slot = self.water_slot[0]
        encoded = self._encode("supply_water_temperature_setpoint", self.water_target, 310.0, 350.0)
        self.water_reset_steps += int(abs(float(action["continuous_action"][slot]) - encoded) > 1e-6)
        self.water_saturated_steps += int(self.required_water_temperature > self.HOT_WATER_BOOST)
        self.water_target_sum_K += self.water_target
        action["continuous_action"][slot] = encoded
        return action

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            "water_reset_steps": self.water_reset_steps,
            "water_saturated_steps": self.water_saturated_steps,
            "water_discharge_limited_plans": self.water_discharge_limited_plans,
            "water_target_sum_K": self.water_target_sum_K,
        }
