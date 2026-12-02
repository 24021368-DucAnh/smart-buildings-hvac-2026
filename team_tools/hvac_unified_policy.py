"""One climate-agnostic DEV policy with observable thermal regime selection."""

import numpy as np

from team_tools.hvac_adaptive_readback import DispatchTuning
from team_tools.hvac_readback_fast import FastReadbackPolicy
from team_tools.hvac_water_reset import WaterResetAdaptivePolicy


HEATING = DispatchTuning(horizon=2, water_price=.025, fan_price=.12)
WARM = DispatchTuning()


class ThermalRegime:
    """Classify the air side using its estimated maximum-recirculation mix."""

    def __init__(self):
        self.reset()

    def reset(self):
        self.mode = None
        self.pending = None
        self.confirmations = 0

    def update(self, zone, outside, heating_target):
        mixed = .7 * zone + .3 * outside
        # A cooling-only coil cannot lift cold mixed air. The lower anchor
        # retains a margin from the 285 K minimum air setpoint.
        threshold = 281. if self.mode == "extreme" else 279.
        if mixed < threshold:
            choice = "extreme"
        elif mixed < heating_target - (1. if self.mode == "heating" else 2.):
            choice = "heating"
        else:
            choice = "warm"
        if self.mode is None or choice == self.mode:
            self.mode, self.pending, self.confirmations = choice, None, 0
        else:
            if self.pending != choice:
                self.pending, self.confirmations = choice, 0
            self.confirmations += 1
            if self.confirmations >= 3:
                self.mode, self.pending, self.confirmations = choice, None, 0
        return self.mode


def setback_observation(obs, low_indices, *, empty, comfort_or_soon):
    """Offer an experimental off-hours setpoint without changing sensor inputs."""
    if not empty or comfort_or_soon or not len(low_indices):
        return obs
    result = obs.copy()
    original = obs[low_indices]
    result[low_indices] = np.minimum(original, np.maximum(285., original - 4.))
    return result


class UnifiedDispatchPolicy:
    name = "unified_dispatch_research"

    def __init__(self, meta, spec, *, setback=False):
        self.cold = WaterResetAdaptivePolicy(meta, spec)
        self.normal = FastReadbackPolicy(meta, spec)
        self.regime = ThermalRegime()
        self.setback = setback
        fields = {name: i for i, name in enumerate(meta["observation_field_names"])}
        self.outside = [ctrl["oat_idx"] for ctrl in self.normal.ahu_controllers
                        if ctrl["oat_idx"] is not None]
        self.rooms = [idx for ctrl in self.normal.ahu_controllers for _, idx, _ in ctrl["zones"]]
        self.heating_target = float(meta["comfort_temp_window"][0])
        self.schedules = [fields.get("comfort_mode_now"), fields.get("comfort_mode_soon")]
        self.occupants = fields.get("num_occupants")
        norm = meta["observation_normalization_metadata"].get("num_occupants", {})
        self.occupants_scale = float(norm.get("sample_std", 1))
        self.occupants_offset = float(norm.get("sample_mean", 0))
        self.heating_slots = np.array(sorted({
            lo for layout in self.normal.layouts for lo, _ in layout[2] if lo is not None
        }), dtype=int)
        self.reset()

    @property
    def fallback_steps(self):
        return self.cold.fallback_steps + self.normal.fallback_steps

    def reset(self):
        self.regime.reset()
        self.cold.reset()
        self.normal.reset()
        self.active = None
        self.active_mode = None
        self.interventions = dict(B=0, C=0, warm_steps=0, heating_steps=0,
                                  extreme_steps=0, setback_steps=0, mode_switches=0)
        self.cold.interventions = self.interventions

    def get_action(self, obs):
        balance = (self.outside and self.rooms
                   and np.isfinite(obs[self.outside]).all() and np.isfinite(obs[self.rooms]).all())
        if balance:
            zone = self.normal._denormalize_zone_temp(obs[self.rooms].mean())
            outside = float(np.median(obs[self.outside]))
            mode = self.regime.update(zone, outside, self.heating_target)
        else:
            mode = self.regime.mode or "warm"
        self.interventions[mode + "_steps"] += 1
        if self.active_mode is not None and self.active_mode != mode:
            self.interventions["mode_switches"] += 1
        self.active_mode = mode
        engine = self.cold if mode == "extreme" else self.normal
        if self.active is not None and engine is not self.active:
            # Keep fitted coefficients, but discard transitions made by the
            # other controller. The room immediately after a switch is not
            # the response to this controller's last (stale) request.
            if engine is self.normal:
                self.normal.issued = [None] * len(self.normal.layouts)
                for layout in self.normal.layouts:
                    layout[-1].forget_transition()
            else:
                for layout in self.cold.layouts:
                    layout[-1].previous = None
        self.active = engine
        if engine is self.normal:
            self.normal.tuning = HEATING if mode == "heating" else WARM
        data = obs
        if self.setback and mode == "extreme" and self.occupants is not None:
            known = all(i is not None and np.isfinite(obs[i]) for i in self.schedules)
            count = obs[self.occupants] * self.occupants_scale + self.occupants_offset
            data = setback_observation(
                obs, self.heating_slots, empty=np.isfinite(count) and abs(count) < .5,
                comfort_or_soon=not known or any(obs[i] >= .5 for i in self.schedules),
            )
            self.interventions["setback_steps"] += data is not obs
        return engine.get_action(data)
