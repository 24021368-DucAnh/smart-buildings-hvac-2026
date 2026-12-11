"""R17: hourly electricity/gas tradeoff from the public reward defaults.

Only observed hour/day are used. Month is unavailable, so gas uses the annual
mean published price. Weekday holidays cannot be identified from this clock.
This is a ranking surrogate, not the official score.
Team 3, AI-assisted; inherited controller provenance is in PROVENANCE.json.
"""

import math
import numpy as np

from .recovered_pulse import Team3RecoveredPulsePolicy


# Public ElectricityEnergyCost carbon factors, kg CO2/MWh.
CARBON_BY_HOUR = (
    88.19666493, 87.79190866, 87.87607686, 87.83054163, 88.00279618,
    88.19648183, 89.70663283, 93.97947901, 98.85868291, 100.7853521,
    101.3866866, 101.7795612, 102.5919168, 103.4403736, 104.1380294,
    104.7359292, 102.0714466, 97.04226176, 93.57895651, 92.46355045,
    91.72914657, 90.69209747, 89.76552213, 88.99950995,
)
GAS_PRICE_PER_KWH = math.fsum((
    9.02, 8.35, 7.77, 7.26, 6.69, 6.86, 6.77, 6.76, 6.99, 7.19, 7.96, 8.98,
)) / (12.0 * 293.07107)
GAS_CARBON_PER_KWH = 53.12 / 293.07107


def gas_equivalent_electric_weight(hour, day):
    """Marginal normalized cost+carbon ratio; month uses a declared prior."""
    if (not math.isfinite(hour) or not 0.0 <= hour < 24.0
            or type(day) is not int or not 0 <= day <= 6):
        raise ValueError("hour/day must be finite and inside the weekly clock")
    # Float32 time features can decode a few microseconds before an exact hour.
    nearest = round(hour)
    slot = nearest % 24 if abs(hour-nearest) <= 1e-6 else int(hour)
    price = .16 if day >= 5 or slot < 6 or slot >= 19 else (.18 if slot < 12 else .20)
    carbon = CARBON_BY_HOUR[slot] / 1000.0
    cost_scale = 80000.0 * price + 205000.0 * GAS_PRICE_PER_KWH
    carbon_scale = 80000.0 * carbon + 205000.0 * GAS_CARBON_PER_KWH
    electric = price / cost_scale + carbon / carbon_scale
    gas = GAS_PRICE_PER_KWH / cost_scale + GAS_CARBON_PER_KWH / carbon_scale
    return electric / gas


class Team3HourlyEnergyPolicy(Team3RecoveredPulsePolicy):
    name = "team3_hourly_energy_r17"

    def __init__(self, building_meta_data, action_spec=None, *, hourly_energy_enabled=True):
        self.hourly_energy_enabled = bool(hourly_energy_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.hourly_energy_changed_steps = 0
        self.hourly_energy_min_weight = None
        self.hourly_energy_max_weight = None

    def _decide(self, obs):
        previous = self.ELECTRIC_WEIGHT
        has_clock = all(key in self.col for key in (
            "hod_sin_000", "hod_cos_000", "dow_sin_000", "dow_cos_000"))
        if self.hourly_energy_enabled and has_clock:
            hour, day = self._clock(np.asarray(obs, dtype=float).reshape(-1))
            weight = gas_equivalent_electric_weight(hour, day)
            self.ELECTRIC_WEIGHT = weight
            self.hourly_energy_changed_steps += 1
            self.hourly_energy_min_weight = weight if self.hourly_energy_min_weight is None else min(weight, self.hourly_energy_min_weight)
            self.hourly_energy_max_weight = weight if self.hourly_energy_max_weight is None else max(weight, self.hourly_energy_max_weight)
        try:
            return super()._decide(obs)
        finally:
            self.ELECTRIC_WEIGHT = previous

    def experiment_diagnostics(self):
        counters = {**super().experiment_diagnostics(),
                    "hourly_energy_changed_steps": self.hourly_energy_changed_steps}
        if self.hourly_energy_min_weight is not None:
            counters.update(hourly_energy_min_weight=self.hourly_energy_min_weight,
                            hourly_energy_max_weight=self.hourly_energy_max_weight)
        return counters
