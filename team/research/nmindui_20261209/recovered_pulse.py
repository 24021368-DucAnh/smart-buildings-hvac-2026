"""R15 combines R13 recovery targets with R14 occupied two-step planning.

The inherited cooperative lifecycle avoids copying either algorithm.
Team 3, AI-assisted; source and limitations are in R15_RESEARCH.md.
"""

from .empty_recovery import Team3EmptyRecoveryPolicy
from .two_step_pulse import Team3TwoStepPulsePolicy


class Team3RecoveredPulsePolicy(Team3TwoStepPulsePolicy, Team3EmptyRecoveryPolicy):
    name = "team3_recovered_pulse_r15"

    def __init__(self, building_meta_data, action_spec=None, *,
                 pulse_enabled=True, empty_confirm_enabled=True):
        super().__init__(building_meta_data, action_spec, pulse_enabled=pulse_enabled)
        self.empty_confirm_enabled = bool(empty_confirm_enabled)
