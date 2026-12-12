"""R31: directional one-hour thermal reserve over R30. AI-assisted Team 3."""
import numpy as np

from .heated_release import Team3HeatedReleasePolicy


class Team3DirectionalReservePolicy(Team3HeatedReleasePolicy):
    name = "team3_directional_reserve_r31"

    def __init__(self, meta, action_spec=None, *, reserve_enabled=True):
        self.reserve_enabled = reserve_enabled
        super().__init__(meta, action_spec)

    def reset(self):
        super().reset()
        self.errors = []
        self.reserve_relaxed = self.reserve_tightened = 0

    def _targets(self, obs, estimate, hour, day):
        targets = super()._targets(obs, estimate, hour, day)
        low, high, now, engaged = targets
        if not self.reserve_enabled:
            return targets
        error = getattr(self, "innovation", None)
        if not now or not engaged or error is None or not np.isfinite(error).all():
            self.errors.clear()
            return targets
        self.errors.append(error.copy())
        self.errors = self.errors[-12:]
        if self.seen is None or not np.isfinite(hour):
            return targets
        return (*self._reserve(low, high, estimate), now, engaged)

    def _reserve(self, low, high, estimate):
        cold, hot = self.comfort
        valid = ((low >= cold) & (high <= hot) & (low < high)
                 & np.isfinite(self.seen) & np.isfinite(estimate))
        # Negative innovation means colder than predicted. Keep distinct tails.
        history = np.stack(self.errors)
        floor = self.BASE_MARGIN - self.RELAX_MAX
        lower = cold + np.clip(floor - history.min(axis=0), floor, self.MAX_MARGIN)
        upper = hot - np.clip(floor + history.max(axis=0), floor, self.MAX_MARGIN)
        stable = (valid & (len(self.errors) == 12) & (self.margin_credit >= self.RELAX_MAX)
                  & (self.seen >= cold) & (self.seen <= hot)
                  & (estimate >= cold) & (estimate <= hot))
        # Before earning the full credit only tighten the threatened side.
        lo = np.where(stable, lower, np.maximum(low, lower))
        hi = np.where(stable, upper, np.minimum(high, upper))
        apply = valid & (lo < hi)
        self.reserve_relaxed += int((apply & ((lo < low) | (hi > high))).sum())
        self.reserve_tightened += int((apply & ((lo > low) | (hi < high))).sum())
        return np.where(apply, lo, low), np.where(apply, hi, high)

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), "reserve_relaxed": self.reserve_relaxed,
                "reserve_tightened": self.reserve_tightened}
