"""R16 adds the existing economic water reset to the R15 controller.

Parent control equations are unchanged. Team 3, AI-assisted integration;
see R16_RESEARCH.md for the separate experiment and model limits.
"""

from .economic_water import Team3EconomicWaterPolicy
from .recovered_pulse import Team3RecoveredPulsePolicy


class Team3RecoveredEconomicWaterPolicy(Team3EconomicWaterPolicy, Team3RecoveredPulsePolicy):
    name = "team3_recovered_economic_water_r16"
