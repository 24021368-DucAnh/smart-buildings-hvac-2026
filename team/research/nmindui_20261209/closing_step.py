"""R27: align the final occupied decision with the scheduled closing boundary.

Team 3, AI-assisted. R20 adapts CtrlX margins, R04 inherits nmindui V2.
"""
import numpy as np

from .earned_margin import Team3EarnedMarginPolicy


class Team3ClosingStepPolicy(Team3EarnedMarginPolicy):
    name = "team3_closing_step_r27"

    def __init__(self, meta, action_spec=None, *, closing_enabled=True):
        self.closing_enabled = bool(closing_enabled)
        super().__init__(meta, action_spec)

    def reset(self):
        super().reset()
        self.previous_minute = None
        self.closing_steps = 0

    def _targets(self, obs, estimate, hour, day):
        targets = super()._targets(obs, estimate, hour, day)
        low, high, now, engaged = targets
        previous, self.previous_minute = self.previous_minute, None
        if (not self.closing_enabled or "evening_start_hour" not in self.meta
                or self.now_col is None or obs[self.now_col] != 1
                or not now or not engaged or not np.isfinite(hour)):
            return targets
        sin, cos = self.col.get("hod_sin_000"), self.col.get("hod_cos_000")
        soon = self.col.get("comfort_mode_soon")
        if sin is None or cos is None or soon is None:
            return targets
        if not abs(np.hypot(obs[sin], obs[cos]) - 1.) < 1e-4:
            return targets
        minute = hour * 60.
        self.previous_minute = minute
        # Require a measured five-minute cadence and a scheduled transition.
        # The 1-hour mode bit is only a cross-check, not a five-minute forecast.
        if (previous is not None and abs(minute - previous - 5.) < .001
                and abs(self.day_end * 60. - minute - 5.) < .001
                and obs[soon] == 0):
            self.closing_steps += 1
            # R20 still builds the actual OFF plan, observer record and pump state.
            return low, high, now, False
        return targets

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), "closing_steps": self.closing_steps}
