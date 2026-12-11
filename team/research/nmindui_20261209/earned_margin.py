"""R20: earned comfort-margin relaxation on R04, Team 3 AI-assisted.

Adapted from the earned-margin mechanism in MorS1337/sb26-stop-heating CtrlX
(Apache-2.0). Adds observed/estimated-temperature gating and daily reset.
"""

import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy


class Team3EarnedMarginPolicy(Team3FlowPreservingPressurePolicy):
    name = 'team3_earned_margin_r20'
    RELAX_MAX = .04
    RELAX_UP = .0004
    RELAX_DOWN = .01
    SETTLE_HOURS = 1.

    def __init__(self, building_meta_data, action_spec=None, *, earned_margin_enabled=True):
        self.earned_margin_enabled = bool(earned_margin_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.margin_credit = np.zeros(self.nz)
        self.margin_relax_steps = 0
        self.margin_relax_K_zone_steps = 0.
        self.margin_relax_max_K = 0.
        self.margin_violating_zone_steps = 0

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        if not self.earned_margin_enabled:
            return low, high, now, engaged
        if (not now or not engaged or self.seen is None
                or (hour-self.day_start) % 24. < self.SETTLE_HOURS):
            self.margin_credit.fill(0.)
            return low, high, now, engaged
        eligible = (low >= self.comfort[0]) & (high <= self.comfort[1])
        inside = (np.isfinite(self.seen) & np.isfinite(estimate)
                  & (self.seen >= self.comfort[0]) & (self.seen <= self.comfort[1])
                  & (estimate >= self.comfort[0]) & (estimate <= self.comfort[1]))
        self.margin_credit = np.where(eligible,
            np.clip(self.margin_credit + np.where(inside, self.RELAX_UP, -self.RELAX_DOWN),
                    0., self.RELAX_MAX), 0.)
        self.margin_violating_zone_steps += int(np.sum(eligible & ~inside))
        remaining_margin = max(0., self.BASE_MARGIN-self.RELAX_MAX)
        available = np.maximum(np.minimum(low-self.comfort[0], self.comfort[1]-high)
                               - remaining_margin, 0.)
        relaxation = np.where(eligible & inside, np.minimum(self.margin_credit, available), 0.)
        if np.any(relaxation > 0.):
            self.margin_relax_steps += 1
            self.margin_relax_K_zone_steps += float(relaxation.sum())
            self.margin_relax_max_K = max(self.margin_relax_max_K, float(relaxation.max()))
        return low-relaxation, high+relaxation, now, engaged

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                'margin_relax_steps': self.margin_relax_steps,
                'margin_relax_K_zone_steps': self.margin_relax_K_zone_steps,
                'margin_relax_max_K': self.margin_relax_max_K,
                'margin_violating_zone_steps': self.margin_violating_zone_steps}
