"""DEV pressure reset holding ideal coil water flow constant."""

import numpy as np

from team_tools.hvac_adaptive_policy import AdaptiveDispatchPolicy


def reset_water_pressure(fraction):
    """Translate equivalent full-pressure valve openings to pressure and stroke."""
    fraction = np.asarray(fraction, dtype=float)
    peak = float(fraction.max(initial=0.))
    bar = 20. * min(1., max(.05, (peak / .9) ** 2))
    return bar, np.clip(fraction / np.sqrt(bar / 20.), 0, 1)


class WaterResetAdaptivePolicy(AdaptiveDispatchPolicy):
    """Supply the same ideal coil request with lower pump power when feasible."""

    def __init__(self, meta, spec):
        super().__init__(meta, spec)
        self.reheat_slots = np.array(sorted({
            i for row in self.layouts for i in row[5] if i is not None
        }), dtype=int)

    def get_action(self, obs):
        fallbacks = self.fallback_steps
        action = super().get_action(obs)
        if self.fallback_steps != fallbacks or self.water_pressure_idx is None:
            return action
        cont, disc = action["continuous_action"], action["discrete_action"]
        if (not disc[self.water_discrete_idx] or not self.reheat_slots.size
                or cont[self.water_pressure_idx] != 1.):
            return action
        pressure, valve = reset_water_pressure((cont[self.reheat_slots] + 1.) / 2.)
        if pressure < 20.:
            cont[self.water_pressure_idx] = pressure / 10. - 1.
            cont[self.reheat_slots] = 2. * valve - 1.
            if hasattr(self, "interventions"):
                self.interventions["C"] += 1
        return action
