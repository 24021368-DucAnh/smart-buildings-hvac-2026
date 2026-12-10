"""Check R04 reheat when an AHU's total-flow cap is active."""

from types import SimpleNamespace

import numpy as np
import pytest

from smart_buildings.smart_control.simulator import constants
from smart_buildings.smart_control.simulator.air_handler import AirHandler
from smart_buildings.smart_control.simulator.vav import Vav
from team.research.nmindui_20261209.pressure_trim import trim_pressure


def _capped_reheat(pressure, dampers):
    ahu = AirHandler(
        recirculation=0.7,
        supply_air_temperature_setpoint=285,
        fan_static_pressure=pressure,
        fan_efficiency=0.9,
        max_air_flow_rate=0.3,
    )
    # Keep the hot-water flow fixed, with all water going to the first box.
    loop = SimpleNamespace(flow_factor_sum=0.108, total_flow_rate=0.0001)
    boxes = [Vav(rated, 0.108, None, loop, ahu) for rated in (2.0, 1.0)]
    boxes[0].reheat_valve_setting = 1.0
    for box, damper in zip(boxes, dampers, strict=True):
        box.damper_setting = float(damper)

    demands = [box.unrestricted_flow_rate_demand for box in boxes]
    assert sum(demands) > ahu.max_air_flow_rate
    for demand in demands:
        ahu.add_demand(demand)
    assert ahu.air_flow_rate == pytest.approx(0.3)

    # The flexible-floor-plan simulator shares the capped total proportionally.
    for box in boxes:
        box.supply_air_flow_ratio = ahu.air_flow_rate / sum(demands)

    flow = [box.flow_rate_demand for box in boxes]
    reheat = [box.compute_reheat_energy_rate(285.0, 340.0) for box in boxes]
    return flow, reheat


def test_r04_preserves_capped_zone_flow_and_discharge_limited_reheat():
    original_dampers = np.array([0.2, 0.5])
    pressure, dampers = trim_pressure(800.0, original_dampers)
    assert pressure < 800.0

    # The two demands are in a 4:5 ratio and share 0.3 m³/s. The first
    # box has enough hot water to hit the 308.15 K discharge-air limit.
    expected_flow = np.array([4.0, 5.0]) * (0.3 / 9.0)
    expected_heat = (
        expected_flow[0] * constants.AIR_DENSITY * constants.AIR_HEAT_CAPACITY
        * (308.15 - 285.0)
    )
    for applied_pressure, applied_dampers in (
        (800.0, original_dampers),
        (pressure, dampers),
    ):
        flow, reheat = _capped_reheat(applied_pressure, applied_dampers)
        np.testing.assert_allclose(flow, expected_flow, rtol=1e-12, atol=0.0)
        np.testing.assert_allclose(reheat, [expected_heat, 0.0], rtol=1e-12, atol=0.0)
