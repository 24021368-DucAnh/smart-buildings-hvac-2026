"""Isolate the two directions of R31's interval changes. Team 3, AI-assisted."""
import numpy as np

from .directional_reserve import Team3DirectionalReservePolicy


class Team3RelaxOnlyPolicy(Team3DirectionalReservePolicy):
    name = "team3_relax_only_r32"

    def _reserve(self, low, high, estimate):
        proposed_low, proposed_high = super()._reserve(low, high, estimate)
        # The parent counts both proposed changes. Keep only the executed one.
        self.reserve_tightened = 0
        return np.minimum(low, proposed_low), np.maximum(high, proposed_high)


class Team3TightenOnlyPolicy(Team3DirectionalReservePolicy):
    name = "team3_tighten_only_r32t"

    def _reserve(self, low, high, estimate):
        proposed_low, proposed_high = super()._reserve(low, high, estimate)
        self.reserve_relaxed = 0
        return np.maximum(low, proposed_low), np.minimum(high, proposed_high)
