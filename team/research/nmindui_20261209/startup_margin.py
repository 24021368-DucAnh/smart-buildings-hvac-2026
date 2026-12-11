"""R10: retain R04 during startup and calibrate R08 only after startup.

The one-hour split is a declared development hypothesis motivated by R08's
morning residual slices. It requires new paired evidence. AI-assisted.
"""

from .forecast_margin import Team3ForecastMarginPolicy


class Team3StartupMarginPolicy(Team3ForecastMarginPolicy):
    name = "team3_startup_margin_r10"
    MARGIN_STARTUP_HOURS = 1.0
