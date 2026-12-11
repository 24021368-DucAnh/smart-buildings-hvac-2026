"""Directional coast check on the imported Team 3 R20 earned margin. AI-assisted."""
import numpy as np
from .earned_margin import Team3EarnedMarginPolicy


class Team3PassiveReservePolicy(Team3EarnedMarginPolicy):
    name = "team3_passive_reserve"

    def __init__(self, building_meta_data, action_spec=None, *, reserve_enabled=True, **kwargs):
        self.reserve_enabled = reserve_enabled
        super().__init__(building_meta_data, action_spec, **kwargs)

    def reset(self):
        super().reset()
        self.restored_lower = 0
        self.restored_upper = 0

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        if not self.reserve_enabled or not now or not engaged or self.mass is None:
            return low, high, now, engaged
        # A released zone uses setback targets and earns no credit in R20.
        eligible = self.margin_credit > 0
        if not eligible.any():
            return low, high, now, engaged
        mass_next = self.mass + self.MASS_RATE * (estimate - self.mass)
        drift = self._mode_load(now) + self.coupling * mass_next
        coast = (estimate + self.gain * drift) / (1.0 + self.gain * self.coupling)
        margin = np.clip(self.BASE_MARGIN + self.MARGIN_SIGMA * self.noise, self.BASE_MARGIN, self.MAX_MARGIN)
        native_low, native_high = self.comfort[0] + margin, self.comfort[1] - margin
        cold = eligible & (coast < self.comfort[0]) & (low < native_low)
        warm = eligible & (coast > self.comfort[1]) & (high > native_high)
        self.restored_lower += int(cold.sum())
        self.restored_upper += int(warm.sum())
        return np.where(cold, native_low, low), np.where(warm, native_high, high), now, engaged

    def experiment_diagnostics(self):
        return dict(super().experiment_diagnostics(), restored_lower=self.restored_lower, restored_upper=self.restored_upper)
