"""AI-assisted composition of inherited Team 3 R20 and hydraulic trim.

R20: MorS1337 CtrlX earned-margin idea, Apache-2.0; see NOTICE and handoff.
Observer, occupancy sensing, dispatch and margin constants remain inherited.
Only the constructor bridges the two independent feature flags.
"""
from .earned_margin import Team3EarnedMarginPolicy
from .hydraulic_trim import Team3HydraulicTrimPolicy


class Team3EarnedHydraulicPolicy(Team3EarnedMarginPolicy, Team3HydraulicTrimPolicy):
    name = 'team3_earned_hydraulic_research'

    def __init__(self, meta, action_spec=None, *, earned_margin_enabled=True,
                 hydraulic_trim_enabled=True):
        super().__init__(meta, action_spec, earned_margin_enabled=earned_margin_enabled)
        self.hydraulic_trim_enabled = bool(hydraulic_trim_enabled)
