"""Experimental cold-night setback with a causal recovery ramp."""

import math

import numpy as np

from team_tools.hvac_unified_policy import UnifiedDispatchPolicy


def recovery_depth(hour_sin, hour_cos, day_sin, day_cos, opening):
    values = (hour_sin, hour_cos, day_sin, day_cos, opening)
    if not all(math.isfinite(v) for v in values):
        return 0.
    hour = (math.atan2(hour_sin, hour_cos) % math.tau) * (24 / math.tau)
    day = round((math.atan2(day_sin, day_cos) % math.tau) * (7 / math.tau)) % 7
    if day >= 5 or hour > opening + 1e-8:
        return 4.
    time_left = opening - hour
    return 4. * min(1., max(0., (time_left - 1.) / 3.))


class RampedSetbackPolicy(UnifiedDispatchPolicy):
    def __init__(self, meta, spec, *, shallow=False):
        self.shallow = shallow
        super().__init__(meta, spec)
        self.opening = float(meta["morning_start_hour"])
        self.clock = (
            self.normal.hod_sin_index, self.normal.hod_cos_index,
            self.normal.dow_sin_index, self.normal.dow_cos_index,
        )

    def get_action(self, obs):
        if (self.occupants is None or not len(self.heating_slots) or not self.rooms
                or not self.outside or not all(i is not None for i in self.schedules)
                or not np.isfinite(obs[self.schedules]).all() or any(obs[i] >= .5 for i in self.schedules)
                or not abs(obs[self.occupants] * self.occupants_scale + self.occupants_offset) < .5):
            return super().get_action(obs)
        zone = self.normal._denormalize_zone_temp(obs[self.rooms].mean())
        outside = np.median(obs[self.outside])
        if not .7 * zone + .3 * outside < (281. if self.regime.mode == "extreme" else 279.):
            return super().get_action(obs)
        depth = recovery_depth(*obs[list(self.clock)], self.opening)
        if self.shallow:
            depth = min(depth, 2.)
        if depth <= 1e-6:
            return super().get_action(obs)
        data = obs.copy()
        current = obs[self.heating_slots]
        data[self.heating_slots] = np.minimum(current, np.maximum(285., current - depth))
        self.interventions["setback_steps"] += 1
        return super().get_action(data)
