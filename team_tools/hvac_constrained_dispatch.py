"""Comfort-constrained allocation on the team's existing thermal predictions.

AI-assisted adaptation of Chen et al., arXiv:2611.33946v1, Section 4;
not a reproduction of their implicit one-step model or identification.
Energy uses inherited fan/coil proxies, not exact official cost/carbon.
"""

from math import sqrt

import numpy as np
from numba import njit

from team_tools.hvac_thermal_dispatch import (
    AIR_CAPACITY, MAX_DISCHARGE_K, AirPlan, PRESSURE, SUPPLY_SETTING,
)


@njit
def _room_allocation(zone, projected, gain, low, high, minimum, maximum,
                     supply, coil, electrical, water_price, fan_price):
    air = AIR_CAPACITY * (supply - zone)
    discharge = AIR_CAPACITY * max(MAX_DISCHARGE_K - supply, 0.)
    # Physical polygon plus the two break lines of the L1 comfort violation.
    lines = np.array(((1., 0., minimum), (1., 0., maximum), (0., 1., 0.),
                      (0., 1., coil), (-discharge, 1., 0.),
                      (air, 1., (low - projected) / gain),
                      (air, 1., (high - projected) / gain)))
    best_gap = best_cost = np.inf
    best_flow = best_heat = 0.
    for i in range(7):
        for j in range(i):
            a, b, c = lines[i]
            d, e, f = lines[j]
            det = a * e - b * d
            if abs(det) <= 1e-12:
                continue
            flow, heat = (c * e - b * f) / det, (a * f - c * d) / det
            if (not np.isfinite(flow) or not np.isfinite(heat)
                    or flow < minimum - 1e-9 or flow > maximum + 1e-9
                    or heat < -1e-9 or heat > coil + 1e-9
                    or heat > discharge * flow + 1e-9):
                continue
            # Repair only boundary roundoff, then recompute objective/heat.
            flow = min(max(flow, minimum), maximum)
            heat = min(max(heat, 0.), coil, discharge * flow)
            predicted = projected + gain * (air * flow + heat)
            gap = max(low - predicted, 0.) + max(predicted - high, 0.)
            cost = fan_price * electrical * flow + water_price * heat
            if (gap < best_gap - 1e-9 or
                    (abs(gap - best_gap) <= 1e-9 and cost < best_cost - 1e-12)):
                best_gap, best_cost = gap, cost
                best_flow, best_heat = flow, heat
    return best_flow, best_heat, best_gap, best_cost


@njit
def _search(zone, projected, gain, low, high, design, mixed, water,
            water_price, fan_price):
    n = len(zone)
    best_gap = 0.
    for i in range(n):
        best_gap += max(low[i] - projected[i], 0.) + max(projected[i] - high[i], 0.)
    best_cost = best_power = 0.
    optimal = -1
    damper = np.zeros(n)
    delivered = np.zeros(n)
    heating = np.zeros(n)
    saved = np.empty((3, n))
    for row in range(len(PRESSURE)):
        pressure = PRESSURE[row, 0]
        supply = min(mixed, SUPPLY_SETTING[row, 0])
        multiplier = sqrt(pressure / 2000.)
        coil = .56 * max(water - supply, 0.)
        electrical = (1.3 / 900.) * pressure + (AIR_CAPACITY / 3.5) * (mixed - supply)
        gap = cost = power = 0.
        for i in range(n):
            maximum = design[i] * multiplier
            flow, heat, room_gap, room_cost = _room_allocation(
                zone[i], projected[i], gain[i], low[i], high[i], .1 * maximum, maximum,
                supply, coil, electrical, water_price, fan_price,
            )
            gap += room_gap
            cost += room_cost
            power += electrical * flow + heat
            saved[0, i] = flow / maximum
            saved[1, i] = AIR_CAPACITY * flow * (supply - zone[i]) + heat
            saved[2, i] = heat
        # OFF is the first incumbent. Floating ties retain the earlier choice.
        if (gap < best_gap - 1e-9 or
                (abs(gap - best_gap) <= 1e-9 and cost < best_cost - 1e-12)):
            best_gap, best_cost, best_power = gap, cost, power
            optimal = row
            damper[:] = saved[0]
            delivered[:] = saved[1]
            heating[:] = saved[2]
    return optimal, damper, delivered, heating, best_power


def constrained_plan_ahu(zone, projected, gain, low, high, design_flow, outside, water,
                         *, comfort_weight=1., water_price=.065, fan_price=.16):
    """Minimize predicted band violation, then energy proxy over the old AHU grid.

    For a feasible choice, violation is zero and only energy ranks it. Inference
    enumerates 2D polygon vertices; SciPy is used only as an independent test
    oracle. Positive common comfort_weight preserves the caller's interface;
    it cannot alter lexicographic priority. Ties use 1e-9 K and 1e-12 proxy units.
    """
    vectors = tuple(np.asarray(x, dtype=np.float64)
                    for x in (zone, projected, gain, low, high, design_flow))
    if (any(x.ndim != 1 or x.shape != vectors[0].shape or not np.isfinite(x).all()
            for x in vectors) or not vectors[0].size
            or np.any(vectors[2] <= 0) or np.any(vectors[5] <= 0)
            or np.any(vectors[3] > vectors[4])):
        raise ValueError("Finite aligned room vectors, positive gain/flow and ordered bands required")
    scalars = (outside, water, comfort_weight, water_price, fan_price)
    if (any(not np.isscalar(x) or not np.isfinite(x) for x in scalars)
            or comfort_weight <= 0 or water_price < 0 or fan_price < 0):
        raise ValueError("Finite temperatures, positive comfort priority and nonnegative prices required")
    mixed = .7 * vectors[0].mean() + .3 * outside
    row, damper, delivered, heating, power = _search(
        *vectors, mixed, water, water_price, fan_price)
    if row < 0:
        return AirPlan(False, 0., 305., damper, heating.copy(), delivered, heating, 0.)
    supply = min(mixed, SUPPLY_SETTING[row, 0])
    coil = .56 * max(water - supply, 0.)
    valve = heating / coil if coil > 0 else np.zeros_like(heating)
    return AirPlan(True, float(PRESSURE[row, 0]), float(SUPPLY_SETTING[row, 0]),
                   damper, valve, delivered, heating, float(power))


def cold_projection(model, temperature, outside):
    """Read B's existing three-step demand forecast without updating the learner."""
    temp = np.asarray(temperature, dtype=float)
    leakage = np.where(model.accepted >= 12, model.coefficients[:, 0], .015)
    gain = np.where(model.control_samples >= 12, model.coefficients[:, 1], .25)
    return temp + 3 * leakage * (outside - temp), 3 * gain
