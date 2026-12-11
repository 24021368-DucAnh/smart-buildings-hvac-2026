"""R19: model-derived heating ramp on R04; Team 3, AI-assisted.

Uses the inherited air/mass estimates with constant net HVAC heat over the
preheat horizon. See R19_RESEARCH.md for assumptions and limits.
"""

import math

import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy


def preheat_lower_target(temperature, mass, gain, coupling, load, target, steps, beta):
    """Return the first air temperature for a constant-heat terminal target."""
    vectors = [np.asarray(value, dtype=float) for value in
               (temperature, mass, gain, coupling, load, target)]
    temperature, mass, gain, coupling, load, target = vectors
    if (temperature.ndim != 1 or not temperature.size
            or any(value.shape != temperature.shape or not np.isfinite(value).all()
                   for value in vectors)
            or np.any(gain <= 0.) or np.any(coupling < 0.)
            or type(steps) is not int or not 1 <= steps <= 288
            or not math.isfinite(beta) or not 0. <= beta < 1.):
        raise ValueError('invalid preheat model or horizon')
    denominator = 1. + gain*coupling
    free_air, free_mass = temperature.copy(), mass.copy()
    air_response, mass_response = np.zeros_like(temperature), np.zeros_like(temperature)
    with np.errstate(over='raise', invalid='raise', divide='raise'):
        for _ in range(steps):
            free_air = (free_air + gain*(coupling*free_mass + load))/denominator
            air_response = (air_response + gain*(coupling*mass_response + 1.))/denominator
            free_mass += beta*(free_air-free_mass)
            mass_response += beta*(air_response-mass_response)
        heat = np.maximum((target-free_air)/air_response, 0.)
        first_air = (temperature + gain*(coupling*mass + load + heat))/denominator
    if not np.isfinite(first_air).all():
        raise ValueError('nonfinite preheat target')
    return first_air


class Team3ModelPreheatPolicy(Team3FlowPreservingPressurePolicy):
    name = 'team3_model_preheat_r19'

    def __init__(self, building_meta_data, action_spec=None, *, model_preheat_enabled=True):
        self.model_preheat_enabled = bool(model_preheat_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.preheat_model_steps = 0
        self.preheat_lowered_zone_steps = 0
        self.preheat_raised_zone_steps = 0
        self.preheat_model_skips = 0

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        if (not self.model_preheat_enabled or now or not engaged
                or self.mass is None or self.now_col is None):
            return low, high, now, engaged
        margin = np.clip(self.BASE_MARGIN+self.MARGIN_SIGMA*self.noise,
                         self.BASE_MARGIN, self.MAX_MARGIN)
        comfort_low = self.comfort[0]+margin
        heating = estimate < comfort_low
        if not np.any(heating):
            return low, high, now, engaged
        steps = max(1, math.ceil(self._hours_to_start(hour, day)*12.-3.-1e-6))
        mass_now = self.mass+self.MASS_RATE*(estimate-self.mass)
        try:
            requested = preheat_lower_target(estimate, mass_now, self.gain, self.coupling,
                                              self._mode_load(False), comfort_low,
                                              steps, self.MASS_RATE)
        except (ValueError, TypeError, FloatingPointError, OverflowError):
            self.preheat_model_skips += 1
            return low, high, now, engaged
        requested = np.clip(requested, self.comfort[0]-self.SETBACK_COLD, comfort_low)
        requested = self._limit_preheat(requested, low)
        result = np.where(heating, requested, low)
        changed = np.abs(result-low) > 1e-9
        if np.any(changed):
            self.preheat_model_steps += 1
            self.preheat_lowered_zone_steps += int(np.sum(result < low-1e-9))
            self.preheat_raised_zone_steps += int(np.sum(result > low+1e-9))
        return result, high, now, engaged

    def _limit_preheat(self, requested, original):
        return requested

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                'preheat_model_steps': self.preheat_model_steps,
                'preheat_lowered_zone_steps': self.preheat_lowered_zone_steps,
                'preheat_raised_zone_steps': self.preheat_raised_zone_steps,
                'preheat_model_skips': self.preheat_model_skips}


class Team3ConservativePreheatPolicy(Team3ModelPreheatPolicy):
    """R21 ablation: retain R04 whenever the model requests a higher target."""

    name = 'team3_conservative_preheat_r21'

    def _limit_preheat(self, requested, original):
        return np.minimum(requested, original)
