"""R30: protect ambiguous departures only after sustained reheat.

Team 3, AI-assisted. Combines R28 local evidence with R28C service cycle.
"""
import numpy as np

from .release_confidence import Team3ReleaseConfidencePolicy
from .service_cycle import Team3ServiceCyclePolicy


class Team3HeatedReleasePolicy(Team3ReleaseConfidencePolicy, Team3ServiceCyclePolicy):
    name = "team3_heated_release_r30"

    def reset(self):
        super().reset()
        self.skipped_unheated = 0

    def _sense(self, obs):
        if not self.confidence_enabled:
            return super()._sense(obs)
        prior = self.unconfirmed.copy()
        super()._sense(obs)
        new = self.unconfirmed & ~prior
        if not new.any():
            return
        # applied contains the four previous modeled delivered coil powers.
        # Never revoke a prior protection just because its heat demand fell.
        warm = np.zeros(self.nz, dtype=bool)
        if len(self.applied) == 4:
            heat = np.stack([record[2] for record in self.applied])
            warm = np.all(np.isfinite(heat) & (heat > 1.), axis=0)
        rejected = new & ~warm
        self.unconfirmed[rejected] = False
        self.skipped_unheated += int(rejected.sum())
        self.blocked_releases -= int(rejected.sum())

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), "skipped_unheated": self.skipped_unheated}
