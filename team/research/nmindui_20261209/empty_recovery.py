"""R13: recovery-aware preheat after an early-confirmed empty day.

Uses the inherited mass time constant to relax only the preheat lead ceiling.
The existing lead request and target ramp remain. Team 3, AI-assisted.
"""

import math

import numpy as np

from .empty_confirm import Team3AdaptiveEmptyConfirmPolicy


class Team3EmptyRecoveryPolicy(Team3AdaptiveEmptyConfirmPolicy):
    name = "team3_empty_recovery_r13"

    def reset(self):
        super().reset()
        self.empty_recovery_pending = False
        self.empty_recovery_preheat_steps = 0

    def _finalize_day(self):
        self.empty_recovery_pending = (
            self.empty_early_confirmed_today and not self.empty_day_had_occupants)
        super()._finalize_day()

    def _targets(self, obs, estimate, hour, day):
        original_ceiling = self.LEAD_MAX_HOURS
        now = bool(obs[self.now_col] > .5) if self.now_col is not None else (
            self.day_start <= hour < self.day_end)
        if self.empty_recovery_pending and not now:
            # One mass time constant, rounded up to a whole hour (4 h at beta=.022).
            mass_hours = -1.0 / (12.0 * math.log1p(-self.MASS_RATE))
            self.LEAD_MAX_HOURS = max(original_ceiling, math.ceil(mass_hours))
        try:
            result = super()._targets(obs, estimate, hour, day)
        finally:
            self.LEAD_MAX_HOURS = original_ceiling
        low, high, now, engaged = result
        if (self.empty_recovery_pending and not now and engaged
                and self._hours_to_start(hour,day) > original_ceiling):
            self.empty_recovery_preheat_steps += 1
        if now and self.count_col is not None:
            count = float(obs[self.count_col])
            if np.isfinite(count) and count > 0. and abs(count-round(count)) <= 1e-6:
                self.empty_recovery_pending = False
        return low, high, now, engaged

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                "empty_recovery_preheat_steps": self.empty_recovery_preheat_steps,
                "empty_recovery_pending": int(self.empty_recovery_pending)}
