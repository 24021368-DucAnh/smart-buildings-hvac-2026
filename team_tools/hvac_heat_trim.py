"""Limited room-specific correction for repeat cold shortfall."""

import numpy as np

from team_tools.hvac_unified_policy import UnifiedDispatchPolicy


def persistent_shortfall(state, temperature, low):
    error = np.maximum(low - temperature - .15, 0.)
    return np.minimum(1.2, .94 * state + .08 * error)


class HeatTrimPolicy(UnifiedDispatchPolicy):
    def __init__(self, meta, spec):
        super().__init__(meta, spec)
        pairs = [(temp, lo, hi) for layout in self.normal.layouts
                 for temp, (lo, hi) in zip(layout[1], layout[2], strict=True)
                 if lo is not None and hi is not None]
        self.trim_indices = tuple(np.array([x[i] for x in pairs], dtype=int) for i in range(3))
        self.trim = np.zeros(len(pairs))

    def reset(self):
        super().reset()
        self.interventions["trim_steps"] = 0
        if hasattr(self, "trim"):
            self.trim.fill(0.)

    def get_action(self, obs):
        temp_idx, low_idx, high_idx = self.trim_indices
        now = self.schedules[0]
        if (now is None or not self.outside or not len(temp_idx) or not np.isfinite(obs).all()
                or obs[now] < .5 or np.median(obs[self.outside]) > self.heating_target - 6.):
            self.trim *= .94
            return super().get_action(obs)
        temperature = self.normal._denormalize_zone_temp(obs[temp_idx])
        low, high = obs[low_idx], obs[high_idx]
        self.trim = persistent_shortfall(self.trim, temperature, low)
        updated = np.minimum(low + self.trim, np.maximum(low, high - .45))
        if not np.any(updated > low):
            return super().get_action(obs)
        data = obs.copy()
        data[low_idx] = updated
        self.interventions["trim_steps"] += 1
        return super().get_action(data)
