"""Allocate plant effort by forecast comfort and estimated energy, for DEV."""

import numpy as np

from team_tools.hvac_thermal_dispatch import (
    AIR_CAPACITY, MAX_DISCHARGE_K, AirPlan, PRESSURE, SUPPLY_SETTING,
)


def _outside_band(t, low, high):
    return np.maximum(low - t, 0) + np.maximum(t - high, 0)


def _penalty(gap):
    return np.minimum(gap, 5) + .2 * np.maximum(gap - 5, 0) ** 2


def plan_ahu(zone, projected, gain, low, high, design_flow, outside, water,
             *, comfort_weight=1.0, water_price=.065, fan_price=.16):
    zone, t, gain, low, high, design = (np.asarray(x, dtype=float) for x in
                                        (zone, projected, gain, low, high, design_flow))
    idle = AirPlan(False, 0, 305, np.zeros_like(zone), np.zeros_like(zone),
                   np.zeros_like(zone), np.zeros_like(zone), 0)
    gap = _outside_band(t, low, high)
    if not gap.any():
        return idle
    mixed = .7 * zone.mean() + .3 * outside
    supply = np.minimum(mixed, SUPPLY_SETTING)
    capacity = design * np.sqrt(PRESSURE / 2000)
    air = AIR_CAPACITY * (supply - zone)
    warm = AIR_CAPACITY * (np.maximum(MAX_DISCHARGE_K, supply) - zone)
    max_coil = .56 * np.maximum(water - supply, 0)
    request = (np.clip(t, low, high) - t) / gain
    heat_flow = np.maximum(request, 0) / np.maximum(warm, 1e-5)
    cool_flow = np.minimum(request, 0) / np.minimum(air, -1e-5)
    # Compare air-only and combined coil solutions across candidate flows.
    fraction = np.stack((
        np.full_like(capacity, .1),
        np.clip((heat_flow + cool_flow) / capacity, .1, 1),
        np.full_like(capacity, .25),
        np.full_like(capacity, .5),
        np.ones_like(capacity),
    ), axis=1)
    flow = capacity[:, None, :] * fraction
    passive_kw = flow * air[:, None, :]
    lift_cap = np.minimum(flow * (warm - air)[:, None, :], max_coil[:, None, :])
    after_air = t + gain * passive_kw
    lift = np.clip((low - after_air) / gain, 0, lift_cap)
    # A coil is optional even if the corresponding comfort target is reachable.
    # This allows skipping weak marginal comfort gains that cost more energy.
    after_heat = after_air + gain * lift
    penalty_off = comfort_weight * _penalty(_outside_band(after_air, low, high))
    penalty_on = comfort_weight * _penalty(_outside_band(after_heat, low, high)) + water_price * lift
    coil = np.where(penalty_on < penalty_off, lift, 0)
    fan_per_flow = (1.3 / 900) * PRESSURE
    cooling_per_flow = (AIR_CAPACITY / 3.5) * (mixed - supply)
    electrical = flow * (fan_per_flow + cooling_per_flow)[:, None, :]
    zone_cost = np.minimum(penalty_off, penalty_on) + fan_price * electrical
    choices = zone_cost.argmin(axis=1)
    value = np.take_along_axis(zone_cost, choices[:, None, :], axis=1).sum(axis=(1, 2))
    row = int(value.argmin())
    if value[row] >= comfort_weight * _penalty(gap).sum():
        return idle
    indices = (row, choices[row], np.arange(len(zone)))
    lift = coil[indices]
    return AirPlan(
        True, float(PRESSURE[row, 0]), float(SUPPLY_SETTING[row, 0]), fraction[indices],
        lift / max(float(max_coil[row, 0]), .001), passive_kw[indices] + lift,
        lift, float(electrical[indices].sum() + lift.sum()),
    )
