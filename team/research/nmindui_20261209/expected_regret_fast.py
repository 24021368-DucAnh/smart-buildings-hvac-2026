"""Opt-in R23 runtime variant: fused Gaussian moments, unchanged MPC search.

AI-assisted implementation of the same R23 expectation. Numba is already a
project dependency. No fastmath, parallel execution, disk cache or curve
approximation. Explicit ufunc signature compiles at import, before requests.
The scalar normal CDF uses erfc; numerical/control equivalence is tested,
not assumed bitwise on every platform. Original R23 and R04 stay immutable.
"""
import math

import numpy as np
from numba import float64, vectorize, njit

from .expected_regret import Team3ExpectedRegretPolicy


@vectorize([float64(float64, float64, float64, float64, float64)],
           nopython=True, fastmath=False, cache=False)
def _shortfall_kernel(mean, sigma, low, high, knee):
    scale = max(sigma, 1e-12)
    total = 0.
    for side in range(2):
        offset = low-mean if side == 0 else mean-high
        if sigma <= 1e-12:
            positive = max(offset, 0.)
            total += positive/knee if positive <= knee else 1.+((positive-knee)/knee)**2
        else:
            a, b = -offset/scale, (knee-offset)/scale
            density_a = math.exp(-.5*a*a)/math.sqrt(2.*math.pi)
            density_b = math.exp(-.5*b*b)/math.sqrt(2.*math.pi)
            cdf_a = .5*math.erfc(-a/math.sqrt(2.))
            cdf_b = .5*math.erfc(-b/math.sqrt(2.))
            tail = .5*math.erfc(-(offset-knee)/scale/math.sqrt(2.))
            linear = offset*(cdf_b-cdf_a)+scale*(density_a-density_b)
            second = ((offset-knee)**2+scale**2)*tail+scale*(offset-knee)*density_b
            total += max(0., linear/knee+tail+second/knee**2)
    return total


def fast_gaussian_shortfall(mean, sigma, low, high, knee=5.):
    """Same broadcast/validation contract as R23's reference helper."""
    mean, sigma = np.broadcast_arrays(np.asarray(mean, dtype=float), np.asarray(sigma, dtype=float))
    if (knee <= 0. or not math.isfinite(knee) or np.any(sigma < 0.)
            or not np.isfinite(mean).all() or not np.isfinite(sigma).all()
            or not math.isfinite(low) or not math.isfinite(high) or low > high):
        raise ValueError('invalid Gaussian comfort inputs')
    return _shortfall_kernel(mean, sigma, low, high, knee)


@njit(fastmath=False, cache=False)
def _explicit_rollout(temp, mass, load, low, high, gain, tie, noise, shares,
                      initial_flow, max_flow, profiles, outside, water, other,
                      coefficients, gas_reference, comfort, constants):
    """R22 equations for R23's explicit-mode candidates, fused across stages.

    Reference/AUTO continuation still uses the original Python implementation.
    This kernel does not sample controls, update learners, select elites or
    issue actions. Reductions may differ in last bits from NumPy pairwise sums.
    """
    air_wk, design, floor, recirc_cap, damper_floor, discharge, coil_wk, fan_eff, cop, mass_rate, electric_weight = constants
    count, horizon, _ = profiles.shape
    zones = len(temp)
    state = np.empty((count, zones)); slab = np.empty_like(state); flow = np.empty_like(state)
    for row in range(count):
        state[row] = temp; slab[row] = mass; flow[row] = initial_flow
    costs = np.zeros(count)
    first_run = np.empty(count, dtype=np.int64)
    first_pressure = np.empty(count); first_setpoint = np.empty(count); first_recirc = np.empty(count)
    first_damper = np.empty_like(state); first_conductance = np.empty_like(state)
    first_supply = np.empty_like(state); first_coil = np.empty_like(state); first_temp = np.empty_like(state)
    conductance = np.empty(zones); coil = np.empty(zones); damper = np.empty(zones)
    other_sum, other_max, other_on = other
    other_pressure = min(20., 1.03*other_max**2) if other_on else 0.
    for step in range(horizon):
        for row in range(count):
            controls = profiles[row, step]
            pressure = floor*math.exp(math.log(design/floor)*controls[0])
            setpoint = 285.+20.*controls[1]; recirc = recirc_cap*controls[2]
            weighted_temp = 0.; total_flow = 0.
            for z in range(zones):
                weighted_temp += flow[row, z]*state[row, z]; total_flow += flow[row, z]
            back = weighted_temp/max(total_flow, 1e-9)
            mixed = recirc*back+(1.-recirc)*outside
            supply = min(setpoint, mixed)
            hot = min(discharge, water)
            water_cap = coil_wk*math.sqrt(20.)*max(water-supply, 0.)
            any_coil = False
            for z in range(zones):
                eligible = low[z] >= comfort[0] and high[z] <= comfort[1]
                reserve = controls[3]*(high[z]-low[z])*eligible
                lo = low[z]+reserve; hi = high[z]-reserve
                pull = load[z]+tie[z]*slab[row, z]
                nl = (lo-state[row, z])/gain[z]+tie[z]*lo-pull
                nh = (hi-state[row, z])/gain[z]+tie[z]*hi-pull
                full = air_wk*max_flow[z]*math.sqrt(pressure/design)
                least = damper_floor*full
                useful = max(least, water_cap/max(hot-supply, .5))
                heating = least*(supply-lo) < nl
                g_heat = min(max(max(least, nl/max(hot-lo, .5)), least), min(full, useful))
                if supply > lo+.5:
                    g_heat = min(max(nl/max(supply-lo, .5), least), full)
                heat = min(max(nl+g_heat*(lo-supply), 0.), min(g_heat*max(hot-supply, 0.), water_cap))
                cooling = least*(supply-hi) > nh
                g_cool = (min(max(-nh/max(hi-supply, .3), least), full)
                          if supply < hi-.3 else (full if supply < state[row, z] else least))
                conductance[z] = g_heat if heating else (g_cool if cooling else least)
                coil[z] = heat if heating else 0.
                any_coil = any_coil or coil[z] > 1.
                damper[z] = min(max(conductance[z]/max(full, 1e-9), damper_floor), 1.)
            if not (any_coil or other_on):
                coil[:] = 0.
            run = controls[4] >= .5
            if not run:
                conductance[:] = 0.; coil[:] = 0.; damper[:] = damper_floor
                supply = outside; pressure = 0.; setpoint = 305.; recirc = recirc_cap
            air = 0.; gas = 0.; max_damper = 0.; want_sum = 0.; want_max = other_max
            for z in range(zones):
                air += conductance[z]; gas += coil[z]
                max_damper = max(max_damper, damper[z])
                want = coil[z]/(coil_wk*max(water-supply, 1.))
                want_sum += want; want_max = max(want_max, want)
            fan_pressure = max(floor, pressure*max_damper**2)
            fan = air/air_wk*fan_pressure/fan_eff*(2.-recirc)
            mixed = recirc*back+(1.-recirc)*outside
            chiller = air*max(mixed-supply, 0.)/cop
            pump_pressure = min(20., 1.03*want_max**2) if (run and any_coil) or other_on else 0.
            volume = (want_sum+other_sum)*coil_wk/(4180.*1000.)
            pump = max(0., 1e5/.98*(pump_pressure*volume-other_pressure*other_sum*coil_wk/(4180.*1000.)))
            inherited = electric_weight*(fan+chiller+pump)+gas
            electric = (inherited-gas)/electric_weight
            ae = coefficients[step, 0]/gas_reference; ag = coefficients[step, 1]/gas_reference
            costs[row] += ae*electric+ag*gas
            risk = 0.; any_moving = False
            for z in range(zones):
                state[row, z] = (state[row, z]+gain[z]*(coil[z]+conductance[z]*supply+tie[z]*slab[row, z]+load[z]))/(1.+gain[z]*(conductance[z]+tie[z]))
                scale = noise[z]*math.sqrt(math.pi/2.)*math.sqrt(step+1.)
                risk += _shortfall_kernel(state[row, z], scale, comfort[0], comfort[1], 5.)*shares[z]
                slab[row, z] += mass_rate*(state[row, z]-slab[row, z])
                any_moving = any_moving or conductance[z] > 0.
            costs[row] += .6/gas_reference*risk
            if any_moving:
                for z in range(zones):
                    flow[row, z] = max(conductance[z]/air_wk, 1e-3)
            if step == 0:
                first_run[row] = int(run); first_pressure[row] = pressure
                first_setpoint[row] = setpoint; first_recirc[row] = recirc
                first_damper[row] = damper; first_conductance[row] = conductance
                first_supply[row, :] = supply; first_coil[row] = coil; first_temp[row] = state[row]
    return (costs, first_run, first_pressure, first_setpoint, first_recirc,
            first_damper, first_conductance, first_supply, first_coil, first_temp, state, slab)


class Team3FastExpectedRegretPolicy(Team3ExpectedRegretPolicy):
    name = 'team3_expected_regret_fast_r23'

    def reset(self):
        super().reset()
        self.runtime_fused_rollouts = 0

    def _rollout(self, group, temp, low, high, load, mass, outside, water,
                 max_flow, profiles, *, first_override=None):
        if (first_override is not None or not (self.regret_enabled and self.horizon_enabled)
                or profiles.shape[2] != 5):
            return super()._rollout(group, temp, low, high, load, mass, outside, water,
                                    max_flow, profiles, first_override=first_override)
        constants = tuple(float(value) for value in (self.AIR_WK, self.DESIGN_PRESSURE, self.PRESSURE_FLOOR,
                     self.RECIRCULATION_CAP, self.DAMPER_FLOOR, self.DISCHARGE_LIMIT,
                     self.COIL_WK, self.FAN_EFFICIENCY, self.COOLING_COP,
                     self.MASS_RATE, self.ELECTRIC_WEIGHT))
        result = _explicit_rollout(temp, mass, load, low, high, self.gain[group],
            self.coupling[group], self.noise[group], self.regret_shares[group],
            self.last_flow[group], max_flow, profiles, outside, water,
            self._other_pump(group, water), self.regret_coeffs,
            self.regret_gas_reference, self.comfort, constants)
        self.runtime_fused_rollouts += 1
        # The learner stores the selected *physical* plan before float32 wire
        # normalization. Last-bit scalar-kernel drift here feeds back through
        # online identification even when the wire action initially matches.
        # Reconstruct the issued stage with the original NumPy operations;
        # fused predictions are used only to score hypothetical trajectories.
        state = np.broadcast_to(temp, (len(profiles), len(group))).copy()
        slab = np.broadcast_to(mass, state.shape).copy()
        flow = np.broadcast_to(self.last_flow[group], state.shape).copy()
        first = self._stage(group, state, slab, load, low, high, outside, water,
                            max_flow, flow, profiles[:, 0], self._other_pump(group, water), step=0)
        first_temp = self._predict(group, state, slab, load, first)
        return result[0], first, first_temp, result[10], result[11]

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), 'runtime_fused_rollouts': self.runtime_fused_rollouts}


def warm_runtime():
    """Compile the production float64/C-order kernel before serving requests.

    Constants are passed in, not frozen in compiled code. The one-zone dummy
    is unrelated to competition observations and changes no policy/RNG state.
    Numba specializes on dtype/layout, not the number of zones/profiles.
    """
    cls = Team3FastExpectedRegretPolicy
    constants = tuple(float(getattr(cls, name)) for name in (
        'AIR_WK', 'DESIGN_PRESSURE', 'PRESSURE_FLOOR', 'RECIRCULATION_CAP',
        'DAMPER_FLOOR', 'DISCHARGE_LIMIT', 'COIL_WK', 'FAN_EFFICIENCY',
        'COOLING_COP', 'MASS_RATE', 'ELECTRIC_WEIGHT'))
    one = np.ones(1); temp = np.full(1, 295.)
    _explicit_rollout(temp, temp, np.zeros(1), np.full(1, 293.15), np.full(1, 297.15),
        one*.002, one*10., one*.1, one, one, one*2., np.zeros((1, 12, 5)),
        280., 332., (0., 0., False), np.ones((12, 2)), 1., (293.15, 297.15), constants)


warm_runtime()
