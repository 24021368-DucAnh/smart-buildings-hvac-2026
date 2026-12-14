"""M50 (R30): guard ambiguous departure releases after sustained reheat."""

import numpy as np

from .dispatch import AdaptiveDispatchPolicy


class HeatedReleasePolicy(AdaptiveDispatchPolicy):
    """Block newly inferred zone vacancy when local innovation is ambiguous and reheat is active."""

    name = "team3_heated_release_r30"

    def __init__(self, meta, action_spec=None, *, confidence_enabled=True, **kwargs):
        self.confidence_enabled = bool(confidence_enabled)
        super().__init__(meta, action_spec, **kwargs)

    def reset(self):
        super().reset()
        self.recent_scores = []
        self.unconfirmed = np.zeros(self.nz, dtype=bool)
        self.blocked_releases = 0
        self.protected_zone_steps = 0
        self.skipped_unheated = 0

    def _departure_scores(self):
        if self.innovation is None or self.sensitivity is None or not self.samples:
            return np.full(self.nz, np.nan)
        raw = -self.innovation / (self.PERSON_W * self.sensitivity)
        score = raw - np.median(raw)
        for group in self.members:
            if group.size >= 4:
                score[group] = raw[group] - np.median(raw[group])
        return score / np.median(self.samples)

    def _sense(self, obs):
        if not self.confidence_enabled:
            return super()._sense(obs)
        prior_unconfirmed = self.unconfirmed.copy()
        before_released = self.released.copy()
        super()._sense(obs)

        # Keep the inherited headcount ledger intact; gate only target relaxation.
        self.unconfirmed &= self.released
        newly_released = self.released & ~before_released
        scores = self._departure_scores()
        if newly_released.any() and len(self.recent_scores) == 4:
            background = np.median(self.recent_scores, axis=0)
            blocked = newly_released & ((scores - background) <= self.OCC_GRAY)
            self.unconfirmed |= blocked
            self.blocked_releases += int(blocked.sum())
        self.recent_scores.append(np.abs(scores))
        self.recent_scores = self.recent_scores[-4:]

        added = self.unconfirmed & ~prior_unconfirmed
        if not added.any():
            return
        warm = np.zeros(self.nz, dtype=bool)
        if len(self.applied) == 4:
            heat = np.stack([record[2] for record in self.applied])
            warm = np.all(np.isfinite(heat) & (heat > 1.0), axis=0)
        rejected = added & ~warm
        self.unconfirmed[rejected] = False
        self.skipped_unheated += int(rejected.sum())
        self.blocked_releases -= int(rejected.sum())

    def _targets(self, obs, estimate, hour, day):
        if not self.confidence_enabled or not self.unconfirmed.any():
            return super()._targets(obs, estimate, hour, day)
        ledger = self.released
        self.released = ledger & ~self.unconfirmed
        try:
            result = super()._targets(obs, estimate, hour, day)
            if result[2] and result[3] and self.leaving and not self.day_off and not self.sense_dead:
                self.protected_zone_steps += int((ledger & self.unconfirmed).sum())
            return result
        finally:
            self.released = ledger

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            "blocked_releases": self.blocked_releases,
            "protected_zone_steps": self.protected_zone_steps,
            "skipped_unheated": self.skipped_unheated,
        }
