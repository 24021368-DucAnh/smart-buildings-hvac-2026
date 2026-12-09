"""Team 3 adaptation of nmindui V2, Apache-2.0. See PROVENANCE.json."""
from .nmindui_original import HeatBalanceDispatchPolicy
import numpy as np


class Team3HeatBalancePolicy(HeatBalanceDispatchPolicy):
    """R01: retain the upstream control decisions."""

    name = 'team3_heat_balance_r01'

    def reset(self):
        super().reset()
        self.last_action = None


class Team3HeatBalanceTrimPolicy(Team3HeatBalancePolicy):
    """R02 research: port the existing HeatTrim cold-shortfall recurrence only.

    Recurrence inherited from Team 3 hvac_heat_trim.py (frozen V1); adaptation
    to native target bands is AI-assisted. No change to upstream observer/grid.
    """

    name = 'team3_heat_balance_trim_r02'

    def __init__(self, building_meta_data, action_spec=None, *, trim_enabled=True):
        self.trim_enabled = bool(trim_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.trim = np.zeros(self.nz)
        self.trim_steps = 0

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        outside = [self._kelvin(obs[c], 'outside_air_temperature_sensor', 290.0)
                   for c in self.outside_col if c is not None]
        if (not self.trim_enabled or not now or not engaged or not outside
                or np.median(outside) > self.comfort[0] - 6.0 or self.seen is None):
            self.trim *= 0.94
            return low, high, now, engaged
        # Release decisions remain authoritative; do not raise their target.
        eligible = low >= self.comfort[0]
        error = np.maximum(low - self.seen - 0.15, 0.0)
        self.trim = np.where(eligible, np.minimum(1.2, 0.94*self.trim + 0.08*error), 0.0)
        updated = np.where(eligible, np.minimum(low + self.trim, np.maximum(low, high - 0.45)), low)
        if np.any(updated > low):
            self.trim_steps += 1
        return updated, high, now, engaged
