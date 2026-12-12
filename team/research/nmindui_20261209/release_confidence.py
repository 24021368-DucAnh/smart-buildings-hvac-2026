"""R28: guard release on recent local innovation magnitude. Team 3, AI-assisted."""
import numpy as np

from .closing_step import Team3ClosingStepPolicy


class Team3ReleaseConfidencePolicy(Team3ClosingStepPolicy):
    name = "team3_release_confidence_r28"

    def __init__(self, meta, action_spec=None, *, confidence_enabled=True):
        self.confidence_enabled = bool(confidence_enabled)
        super().__init__(meta, action_spec)

    def reset(self):
        super().reset()
        self.recent_scores = []
        self.unconfirmed = np.zeros(self.nz, dtype=bool)
        self.blocked_releases = 0
        self.protected_zone_steps = 0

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
        before = self.released.copy()
        super()._sense(obs)
        # Leave the inherited headcount ledger intact. Only gate target relaxation.
        self.unconfirmed &= self.released
        new = self.released & ~before
        scores = self._departure_scores()
        if new.any() and len(self.recent_scores) == 4:
            background = np.median(self.recent_scores, axis=0)
            blocked = new & ((scores - background) <= self.OCC_GRAY)
            self.unconfirmed |= blocked
            self.blocked_releases += int(blocked.sum())
        self.recent_scores.append(np.abs(scores))
        self.recent_scores = self.recent_scores[-4:]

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
        return {**super().experiment_diagnostics(), "blocked_releases": self.blocked_releases,
                "protected_zone_steps": self.protected_zone_steps}
