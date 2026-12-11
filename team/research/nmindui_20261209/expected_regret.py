"""R23: occupancy-normalized, uncertainty-aware regret for the R22 MPC.

Public tariff/carbon priors inherit the official Apache-2.0 cost modules.
The analytic Gaussian expectation is exact under its assumed distribution;
occupancy, error scale, gas price and plant power remain approximations.
See R23_RESEARCH.md. New implementation is AI-assisted.
"""

import math

import numpy as np
from scipy.special import ndtr

from .economic_horizon import Team3EconomicHorizonPolicy
from .policy import Team3HeatBalancePolicy


CARBON_BY_HOUR = np.array([
    88.19666493, 87.79190866, 87.87607686, 87.83054163, 88.00279618,
    88.19648183, 89.70663283, 93.97947901, 98.85868291, 100.7853521,
    101.3866866, 101.7795612, 102.5919168, 103.4403736, 104.1380294,
    104.7359292, 102.0714466, 97.04226176, 93.57895651, 92.46355045,
    91.72914657, 90.69209747, 89.76552213, 88.99950995,
])/1000.
GAS_PRICE = math.fsum([9.02, 8.35, 7.77, 7.26, 6.69, 6.86, 6.77, 6.76, 6.99, 7.19, 7.96, 8.98])/(12.*293.07107)
GAS_CARBON = 53.12/293.07107


def regret_coefficients(hour, day, ahus):
    """Public-prior loss derivatives per watt, without reweighting time."""
    if (not math.isfinite(hour) or not 0. <= hour < 24.
            or type(day) is not int or not 0 <= day <= 6
            or type(ahus) is not int or ahus < 1):
        raise ValueError('invalid observed clock or AHU count')
    nearest = round(hour)
    slot = nearest % 24 if abs(hour-nearest) <= 1e-6 else int(hour)
    price = .16 if day >= 5 or slot < 6 or slot >= 19 else (.18 if slot < 12 else .20)
    carbon = float(CARBON_BY_HOUR[slot])
    cost_scale = ahus*(80000.*price+205000.*GAS_PRICE)
    carbon_scale = ahus*(80000.*carbon+205000.*GAS_CARBON)
    return np.array([.2*price/cost_scale+.2*carbon/carbon_scale,
                     .2*GAS_PRICE/cost_scale+.2*GAS_CARBON/carbon_scale])


def gaussian_shortfall(mean, sigma, low, high, knee=5.):
    """Expected official piecewise shortfall using truncated-normal moments."""
    mean, sigma = np.broadcast_arrays(np.asarray(mean, dtype=float), np.asarray(sigma, dtype=float))
    if (knee <= 0. or not math.isfinite(knee) or np.any(sigma < 0.)
            or not np.isfinite(mean).all() or not np.isfinite(sigma).all()
            or not math.isfinite(low) or not math.isfinite(high) or low > high):
        raise ValueError('invalid Gaussian comfort inputs')
    scale = np.maximum(sigma, 1e-12)
    def side(offset):
        a, b = -offset/scale, (knee-offset)/scale
        density_a = np.exp(-.5*a*a)/math.sqrt(2.*math.pi)
        density_b = np.exp(-.5*b*b)/math.sqrt(2.*math.pi)
        linear = offset*(ndtr(b)-ndtr(a))+scale*(density_a-density_b)
        tail = ndtr((offset-knee)/scale)
        second = ((offset-knee)**2+scale**2)*tail+scale*(offset-knee)*density_b
        expected = np.maximum(0., linear/knee+tail+second/knee**2)
        positive = np.maximum(offset, 0.)
        deterministic = np.where(positive <= knee, positive/knee, 1.+((positive-knee)/knee)**2)
        return np.where(sigma > 1e-12, expected, deterministic)
    return side(low-mean)+side(mean-high)


class Team3ExpectedRegretPolicy(Team3EconomicHorizonPolicy):
    name = 'team3_expected_regret_r23'

    def __init__(self, meta, action_spec=None, *, regret_enabled=True, horizon_enabled=True):
        self.regret_enabled = bool(regret_enabled)
        super().__init__(meta, action_spec, horizon_enabled=horizon_enabled)

    def reset(self):
        super().reset()
        self.regret_reference_targets = None
        self.regret_shares = np.zeros(self.nz)
        self.regret_coeffs = np.tile(regret_coefficients(12., 0, max(1, self.na)), (self.HORIZON, 1))
        self.regret_gas_reference = float(self.regret_coeffs[0, 1])
        self.regret_steps = 0

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        self.regret_reference_targets = None
        current_count = float(obs[self.count_col]) if self.count_col is not None else 1.
        if not math.isfinite(current_count) or current_count <= 0.:
            self.regret_shares.fill(0.)
        if not (self.regret_enabled and self.horizon_enabled and self.horizon_active):
            return low, high, now, engaged
        self.regret_reference_targets = (low.copy(), high.copy())
        raw = np.full(self.nz, float(self._capacity()))
        if self.leaving and not self.sense_dead and not self.day_off:
            raw = np.maximum(raw-self.departures, 0.)
            raw[self.released] = 0.
        if raw.sum() <= 0.:
            raw.fill(1.)
        self.regret_shares = raw/raw.sum() if np.isfinite(current_count) and current_count > 0. else np.zeros(self.nz)
        for step in range(self.HORIZON):
            time = hour+step/12.
            self.regret_coeffs[step] = regret_coefficients(time % 24., (day+int(time//24)) % 7, max(1, self.na))
        self.regret_gas_reference = float(self.regret_coeffs[0, 1])
        regular = (low >= self.comfort[0]) & (high <= self.comfort[1])
        self.regret_steps += 1
        return np.where(regular, self.comfort[0], low), np.where(regular, self.comfort[1], high), now, engaged

    def _base_plan(self, *args):
        original = list(args)
        if self.regret_enabled and self.horizon_enabled and self.regret_reference_targets is not None:
            original[2] = self.regret_reference_targets[0][args[0]]
            original[3] = self.regret_reference_targets[1][args[0]]
        return Team3HeatBalancePolicy._dispatch(self, *original)

    def _seed_controls(self, base):
        seed = super()._seed_controls(base)
        return np.append(seed, .5) if self.regret_enabled and self.horizon_enabled else seed

    def _sample_controls(self, mean, std):
        samples = super()._sample_controls(mean, std)
        if self.regret_enabled and self.horizon_enabled:
            probability = np.clip(mean[:, 4], .05, .95)
            samples[:, :, 4] = self.horizon_rng.random(samples.shape[:2]) < probability
        return samples

    def _energy(self, plan, back, outside, water, other, step=0):
        inherited = super()._energy(plan, back, outside, water, other, step=step)
        if not (self.regret_enabled and self.horizon_enabled):
            return inherited
        gas = plan['coil'].sum(axis=1)
        electric = (inherited-gas)/self.ELECTRIC_WEIGHT
        ae, ag = self.regret_coeffs[step]/self.regret_gas_reference
        return ae*electric+ag*gas

    def _comfort_cost(self, group, state, low, high, step):
        if not (self.regret_enabled and self.horizon_enabled):
            return super()._comfort_cost(group, state, low, high, step)
        scale = self.noise[group]*math.sqrt(math.pi/2.)*math.sqrt(step+1.)
        risk = gaussian_shortfall(state, scale, self.comfort[0], self.comfort[1])
        return .6/self.regret_gas_reference*(risk*self.regret_shares[group]).sum(axis=1)

    def _rollout(self, group, temp, low, high, load, mass, outside, water,
                 max_flow, profiles, *, first_override=None):
        if first_override is not None and self.regret_reference_targets is not None:
            low, high = (values[group] for values in self.regret_reference_targets)
            profiles = profiles[:, :, :4]
        return super()._rollout(group, temp, low, high, load, mass, outside, water,
                                max_flow, profiles, first_override=first_override)

    def _admissible(self, group, temp, low, high, load, mass, result, reference):
        if not (self.regret_enabled and self.horizon_enabled):
            return super()._admissible(group, temp, low, high, load, mass, result, reference)
        regular = (low >= self.comfort[0]) & (high <= self.comfort[1])
        lower = np.where(regular, self.comfort[0], low)
        upper = np.where(regular, self.comfort[1], high)
        allowed = np.isfinite(result[0])
        for index in (2, 3):
            allowed &= np.all(self._gap(result[index], lower, upper)
                       <= self._gap(reference[index], lower, upper)+1e-8, axis=1)
        return allowed

    def _terminal_debt(self, group, temp, low, high, load, mass, result, reference):
        if not (self.regret_enabled and self.horizon_enabled):
            return super()._terminal_debt(group, temp, low, high, load, mass, result, reference)
        gain, tie = self.gain[group], self.coupling[group]
        direction = np.where(load+tie*(mass-temp) <= 0., 1., -1.)
        regular = (low >= self.comfort[0]) & (high <= self.comfort[1])
        debt = (np.maximum(direction*(reference[3]-result[3]), 0.)/gain
                + tie/self.MASS_RATE*np.maximum(direction*(reference[4]-result[4]), 0.))
        ae, ag = self.regret_coeffs[-1]/self.regret_gas_reference
        fuel = np.where(direction > 0., ag, ae/self.COOLING_COP)
        return (debt*fuel*regular).sum(axis=1)

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), 'regret_steps': self.regret_steps}
