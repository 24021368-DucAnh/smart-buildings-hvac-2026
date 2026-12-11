"""Flow-preserving pump pressure trim after R04 (Team 3, AI-assisted).

Inherited controller attribution: PROVENANCE.json. The public zero-header-loss
water model has Q_i = Kv_i * valve_i * sqrt(pressure) / 3600. Open the largest
valve fully and reduce pressure to keep all Q_i unchanged. This does not alter
air dispatch, water temperature, targets, or the observer. Positive unobserved
header resistance is outside this model's guarantee; validate closed loop.
"""

import math

import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy


class Team3HydraulicTrimPolicy(Team3FlowPreservingPressurePolicy):
    name = "team3_hydraulic_trim"

    def __init__(self, building_meta_data, action_spec=None, *, hydraulic_trim_enabled=True):
        self.hydraulic_trim_enabled = bool(hydraulic_trim_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.pump_trim_steps = 0
        self.pump_trim_quantization_skips = 0
        self.pump_flow_max_relative_error = 0.0
        self.pump_hydraulic_Wh_saved = 0.0

    def _decode_action(self, key, value, lo, hi):
        info = self.act_norm.get(key, {})
        lo = float(info.get("min_native_value", lo))
        hi = float(info.get("max_native_value", hi))
        nlo = float(info.get("min_normalized_value", -1.0))
        nhi = float(info.get("max_normalized_value", 1.0))
        return lo + (np.asarray(value, dtype=float) - nlo) * (hi - lo) / (nhi - nlo)

    def _decide(self, obs):
        action = super()._decide(obs)
        if (not self.hydraulic_trim_enabled or len(self.pressure_slot) <= self.na
                or not action["discrete_action"][-1]):
            return action
        continuous = action["continuous_action"]
        slot = self.pressure_slot[-1]
        pkey = "differential_pressure_setpoint"
        vkey = "reheat_valve_percentage_command"
        pressure = float(self._decode_action(pkey, continuous[slot], 0.0, 20.0))
        valves = self._decode_action(vkey, continuous[self.valve_slot], 0.0, 1.0)
        maximum = float(np.max(valves))
        if pressure <= 0.0 or maximum <= 0.0 or maximum >= 1.0:
            return action

        # Round pressure upward by one float32 ULP so the new largest valve
        # remains feasible after normalization. Then check the emitted values,
        # not just the ideal real-number identity.
        desired = pressure * maximum**2
        encoded_pressure = np.nextafter(
            np.float32(self._encode(pkey, desired, 0.0, 20.0)), np.float32(np.inf)
        )
        new_pressure = float(self._decode_action(pkey, encoded_pressure, 0.0, 20.0))
        if not 0.0 < new_pressure < pressure:
            self.pump_trim_quantization_skips += 1
            return action
        encoded_valves = np.asarray(self._encode(
            vkey, valves * math.sqrt(pressure / new_pressure), 0.0, 1.0
        ), dtype=np.float32)
        new_valves = self._decode_action(vkey, encoded_valves, 0.0, 1.0)
        before = valves * math.sqrt(pressure)
        after = new_valves * math.sqrt(new_pressure)
        relative = np.abs(after - before) / np.maximum(before, 1e-10)
        if (not np.isfinite(relative).all() or np.max(relative) > 2e-6
                or np.any(encoded_valves < -1) or np.any(encoded_valves > 1)
                or not -1 <= encoded_pressure <= 1):
            self.pump_trim_quantization_skips += 1
            return action

        result = continuous.copy()
        result[slot] = encoded_pressure
        result[self.valve_slot] = encoded_valves
        self.pump_trim_steps += 1
        self.pump_flow_max_relative_error = max(
            self.pump_flow_max_relative_error, float(np.max(relative))
        )
        # Hydraulic energy only (no assumed pump efficiency); public Kv=0.108.
        self.pump_hydraulic_Wh_saved += (
            1e5 * 0.108 / 3600.0 * float(before.sum()) * (pressure - new_pressure)
            * self.STEP_SECONDS / 3600.0
        )
        return {**action, "continuous_action": result}

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            "pump_trim_steps": self.pump_trim_steps,
            "pump_trim_quantization_skips": self.pump_trim_quantization_skips,
            "pump_flow_max_relative_error": self.pump_flow_max_relative_error,
            "pump_hydraulic_Wh_saved": self.pump_hydraulic_Wh_saved,
        }
