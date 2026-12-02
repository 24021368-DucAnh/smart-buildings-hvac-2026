"""Physics-based sensible heat allocation for one AHU, for DEV experiments."""

from dataclasses import dataclass

import numpy as np


AIR_CAPACITY = 1.206  # kW per (m³/s K)
MAX_DISCHARGE_K = 308.15
PRESSURE, SUPPLY_SETTING = (x.ravel()[:, None] for x in np.meshgrid(
    [200.0, 400.0, 800.0, 1400.0, 2000.0], [285.0, 289.0, 293.0, 298.0, 305.0],
))


@dataclass(frozen=True)
class AirPlan:
    run: bool
    pressure_pa: float
    supply_setpoint_k: float
    damper: np.ndarray
    reheat: np.ndarray
    delivered_kw: np.ndarray
    reheat_kw: np.ndarray
    estimated_plant_kw: float


def plan_air_handler(zone_k, demand_kw, design_flow, outside_k, *, flow_limit=None,
                     water_k=None):
    """Return a shared SAT/pressure and per-zone sensible heat allocation.

    Demand is signed (positive for heat). The reheat allocation is a desired
    fraction of the available air-side lift, before water-side inversion.
    Estimated delivered heat and power rank plans but are not measured outputs.
    """
    temps, demand, capacity = (np.asarray(x, dtype=float)
                               for x in (zone_k, demand_kw, design_flow))
    if (temps.ndim != 1 or temps.shape != demand.shape or temps.shape != capacity.shape
            or not temps.size or not all(np.isfinite(x).all() for x in (temps, demand, capacity))
            or np.any(capacity <= 0) or not np.isfinite(outside_k)
            or (flow_limit is not None and (not np.isfinite(flow_limit) or flow_limit <= 0))
            or (water_k is not None and not np.isfinite(water_k))):
        raise ValueError("Finite aligned zones, demand, temperature and flow required")

    idle = AirPlan(False, 0.0, 305.0, np.zeros_like(temps), np.zeros_like(temps),
                   np.zeros_like(temps), np.zeros_like(temps), 0.0)
    if not np.any(demand):
        return idle

    # Outdoor/return sensible mix and a cooling-only AHU coil. At very low
    # outside temperature, SAT setpoint cannot warm the mixed air.
    mixed = 0.7 * temps.mean() + 0.3 * outside_k
    supply = np.minimum(mixed, SUPPLY_SETTING)
    max_flow = capacity * np.sqrt(PRESSURE / 2000)
    heat_per_flow = AIR_CAPACITY * (np.maximum(supply, MAX_DISCHARGE_K) - temps)
    cool_per_flow = AIR_CAPACITY * (supply - temps)
    workable = np.where(demand > 0, heat_per_flow, -cool_per_flow)
    requested_flow = np.abs(demand) / np.maximum(workable, 1e-6)
    damper = np.where(workable > 0, np.clip(requested_flow / max_flow, 0.1, 1), 0.1)
    flow = damper * max_flow
    if flow_limit is not None:
        flow *= np.minimum(1, flow_limit / flow.sum(axis=1, keepdims=True))

    minimum = flow * cool_per_flow
    maximum = flow * heat_per_flow
    if water_k is not None:
        # Initial zone valve capacity prior at 20 bar. Validate against
        # observed response before treating this as building-specific.
        coil_kw = .56 * np.maximum(water_k - supply, 0)
        maximum = np.minimum(maximum, minimum + coil_kw)
    delivered = np.where(demand > 0, np.clip(demand, minimum, maximum), minimum)
    lift_kw = np.maximum(delivered - minimum, 0)
    reheat = lift_kw / np.maximum(maximum - minimum, 1e-6)
    fan_kw = (1.3 / 900) * flow.sum(axis=1) * PRESSURE[:, 0]
    cooling_kw = (AIR_CAPACITY / 3.5) * np.maximum(mixed - supply[:, 0], 0) * flow.sum(axis=1)
    power_kw = fan_kw + cooling_kw + lift_kw.sum(axis=1)
    error_kw = np.abs(delivered - demand).sum(axis=1)
    rank = error_kw + 0.12 * power_kw
    best = int(np.argmin(rank))
    if rank[best] >= np.abs(demand).sum():
        return idle
    return AirPlan(True, float(PRESSURE[best, 0]), float(SUPPLY_SETTING[best, 0]),
                   damper[best], reheat[best], delivered[best], lift_kw[best], float(power_kw[best]))
