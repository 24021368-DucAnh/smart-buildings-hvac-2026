"""R28C. Compose Team 3's opening MPC and closing decision. AI-assisted."""

from .closing_step import Team3ClosingStepPolicy
from .recovery_mpc import Team3RecoveryPolicy


class Team3ServiceCyclePolicy(Team3RecoveryPolicy, Team3ClosingStepPolicy):
    name = "team3_service_cycle_r28c"

    def __init__(self, meta, action_spec=None, *, startup_enabled=True, closing_enabled=True):
        super().__init__(meta, action_spec, startup_enabled=startup_enabled)
        self.closing_enabled = closing_enabled
