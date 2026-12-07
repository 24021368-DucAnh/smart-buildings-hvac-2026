"""Allocation-light equivalent of the NumPy AHU search for inference."""

from math import sqrt

import numpy as np
from numba import njit

from team_tools.hvac_thermal_dispatch import (
    AIR_CAPACITY, MAX_DISCHARGE_K, AirPlan, PRESSURE, SUPPLY_SETTING,
)


@njit
def _comfort(t, low, high):
    gap = max(low - t, 0.) + max(t - high, 0.)
    tail = max(gap - 5., 0.)
    return min(gap, 5.) + .2 * tail * tail


@njit
def _search(zone, t, gain, low, high, design, mixed, water, weight, water_price, fan_price):
    n = len(zone)
    best = 0.
    for i in range(n):
        best += _comfort(t[i], low[i], high[i])
    best *= weight
    optimal = -1
    damper = np.zeros(n)
    delivered = np.zeros(n)
    reheat = np.zeros(n)
    saved = np.empty((3, n))
    best_power = 0.
    coil_cap = 0.
    if best <= 0.:
        return optimal, damper, delivered, reheat, coil_cap, best_power
    for row in range(len(PRESSURE)):
        pressure = PRESSURE[row, 0]
        supply = min(mixed, SUPPLY_SETTING[row, 0])
        multiplier = sqrt(pressure / 2000.)
        coil_max = .56 * max(water - supply, 0.)
        electrical = (1.3 / 900.) * pressure + (AIR_CAPACITY / 3.5) * (mixed - supply)
        cost = 0.
        power = 0.
        for i in range(n):
            air = AIR_CAPACITY * (supply - zone[i])
            warm = AIR_CAPACITY * (max(MAX_DISCHARGE_K, supply) - zone[i])
            max_flow = design[i] * multiplier
            request = (min(max(t[i], low[i]), high[i]) - t[i]) / gain[i]
            target = (max(request, 0.) / max(warm, 1e-5)
                      + min(request, 0.) / min(air, -1e-5))
            ideal = min(max(target / max_flow, .1), 1.)
            zone_best = np.inf
            zone_damper = zone_heat = zone_coil = zone_power = 0.
            for fraction in (.1, ideal, .25, .5, 1.):
                flow = max_flow * fraction
                air_kw = flow * air
                after_air = t[i] + gain[i] * air_kw
                cap = min(flow * (warm - air), coil_max)
                lift = min(max((low[i] - after_air) / gain[i], 0.), cap)
                after_heat = after_air + gain[i] * lift
                off = weight * _comfort(after_air, low[i], high[i])
                on = weight * _comfort(after_heat, low[i], high[i]) + water_price * lift
                electric = flow * electrical
                candidate = min(off, on) + fan_price * electric
                if candidate < zone_best:
                    zone_best = candidate
                    zone_damper = fraction
                    zone_coil = lift if on < off else 0.
                    zone_heat = air_kw + zone_coil
                    zone_power = electric + zone_coil
            cost += zone_best
            power += zone_power
            saved[0, i], saved[1, i], saved[2, i] = zone_damper, zone_heat, zone_coil
        # Keep the first candidate when the objective is tied to rounding.
        if cost < best - 1e-12:
            best = cost
            optimal = row
            damper[:] = saved[0]
            delivered[:] = saved[1]
            reheat[:] = saved[2]
            best_power = power
            coil_cap = coil_max
    return optimal, damper, delivered, reheat, coil_cap, best_power


def fast_plan_ahu(zone, projected, gain, low, high, design_flow, outside, water,
                  *, comfort_weight=1., water_price=.065, fan_price=.16):
    zone, forecast, authority, low, high, flow = (
        np.asarray(x, dtype=np.float64) for x in (zone, projected, gain, low, high, design_flow)
    )
    mixed = .7 * zone.mean() + .3 * outside
    row, damper, delivered, lift, max_coil, power = _search(
        zone, forecast, authority, low, high, flow, mixed, water,
        comfort_weight, water_price, fan_price,
    )
    if row < 0:
        return AirPlan(False, 0., 305., damper, lift, delivered, lift, 0.)
    return AirPlan(True, float(PRESSURE[row, 0]), float(SUPPLY_SETTING[row, 0]), damper,
                   lift / max(max_coil, .001), delivered, lift, power)
