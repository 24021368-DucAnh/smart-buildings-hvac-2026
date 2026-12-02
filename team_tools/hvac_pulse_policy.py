"""Two-time comfort objective for a single physical heat pulse."""

import numpy as np

from team_tools.hvac_adaptive_readback import ReadbackDispatchPolicy
from team_tools.hvac_response_kernel import FastLagResponse
from team_tools.hvac_thermal_dispatch import (
    AIR_CAPACITY, MAX_DISCHARGE_K, PRESSURE, SUPPLY_SETTING, AirPlan,
)


class PulseResponse(FastLagResponse):
    def projection(self, temperature, outside, horizon=2):
        # There is only one issued action. The delayed term is not replicated
        # over the horizon as if the actuator remained at its current request.
        t = np.asarray(temperature)
        decay = 1 - self.coefficients[:, 0]
        fast, delayed = self.coefficients[:, 1:].T
        first = outside + (t - outside) * decay + delayed * self.previous_heat
        second = outside + (first - outside) * decay
        return np.stack((first, second)), np.stack((fast, decay * fast + delayed))


def plan_pulse(zone, projected, gain, low, high, design_flow, outside, water,
               *, comfort_weight=1., water_price=.065, fan_price=.16):
    zone, t, gain, low, high, design = map(
        lambda x: np.asarray(x, dtype=float), (zone, projected, gain, low, high, design_flow),
    )
    zero = np.zeros_like(zone)
    idle = AirPlan(False, 0., 305., zero, zero, zero, zero, 0.)

    def loss(predicted):
        gap = np.maximum(low - predicted, 0.) + np.maximum(predicted - high, 0.)
        value = np.minimum(gap, 5.) + .2 * np.maximum(gap - 5., 0.)**2
        return comfort_weight * (.45 * value[0] + .55 * value[1])

    if not _positive_cost(loss(t)):
        return idle
    mixture = .7 * zone.mean() + .3 * outside
    supply = np.minimum(mixture, SUPPLY_SETTING)
    flow_max = design * np.sqrt(PRESSURE / 2000.)
    air = AIR_CAPACITY * (supply - zone)
    warm = AIR_CAPACITY * (np.maximum(supply, MAX_DISCHARGE_K) - zone)
    coil_max = .56 * np.maximum(water - supply, 0.)
    initial = []
    for predicted, authority in zip(t, gain, strict=True):
        q = (np.clip(predicted, low, high) - predicted) / np.maximum(authority, .04)
        initial.append((np.maximum(q, 0.) / np.maximum(warm, 1e-5)
                        + np.minimum(q, 0.) / np.minimum(air, -1e-5)) / flow_max)
    fraction = np.stack([np.full_like(flow_max, v) for v in (.1, .25, .5, 1.)] +
                        [np.clip(v, .1, 1.) for v in initial], axis=1)
    flow = flow_max[:, None, :] * fraction
    sensible = flow * air[:, None, :]
    limit = np.minimum(flow * (warm - air)[:, None, :], coil_max[:, None, :])
    lift_options = [np.zeros_like(limit), limit]
    for t_i, g_i in zip(t, gain, strict=True):
        for bound in (low, high):
            target = (bound - t_i) / np.maximum(g_i, .04) - sensible
            lift_options.append(np.clip(target, 0, limit))
    lift = np.stack(lift_options, axis=2)
    delivered = sensible[:, :, None, :] + lift
    thermal = t[:, None, None, None, :] + gain[:, None, None, None, :] * delivered[None]
    electrical = flow * ((1.3 / 900.) * PRESSURE
                         + (AIR_CAPACITY / 3.5) * (mixture - supply))[:, None, :]
    cost = loss(thermal) + water_price * lift + fan_price * electrical[:, :, None, :]
    flattened = cost.reshape(len(PRESSURE), -1, len(zone))
    local = flattened.argmin(axis=1)
    total = np.take_along_axis(flattened, local[:, None, :], axis=1).sum(axis=(1, 2))
    best = int(total.argmin())
    if total[best] >= loss(t).sum() - 1e-12:
        return idle
    flow_idx, lift_idx = divmod(local[best], len(lift_options))
    k = np.arange(len(zone))
    hot = lift[best, flow_idx, lift_idx, k]
    return AirPlan(True, float(PRESSURE[best, 0]), float(SUPPLY_SETTING[best, 0]),
                   fraction[best, flow_idx, k], hot / max(coil_max[best, 0], .001),
                   delivered[best, flow_idx, lift_idx, k], hot,
                   float(electrical[best, flow_idx, k].sum() + hot.sum()))


def _positive_cost(cost):
    return cost.sum() > 1e-12


class PulseDispatchPolicy(ReadbackDispatchPolicy):
    def __init__(self, meta, spec):
        super().__init__(meta, spec, planner=plan_pulse, model_factory=PulseResponse)
