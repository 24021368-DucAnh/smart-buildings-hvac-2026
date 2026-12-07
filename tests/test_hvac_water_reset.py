import numpy as np
import pytest

from team_tools.hvac_water_reset import reset_water_pressure


def test_water_reset_preserves_ideal_flow_and_keeps_reserve():
    fraction = np.array([0.0, .03, .25, .47])
    bar, valve = reset_water_pressure(fraction)
    assert 1 < bar < 20
    assert valve.max() == pytest.approx(.9)
    np.testing.assert_allclose(valve * np.sqrt(bar / 20), fraction)


def test_water_reset_uses_full_pressure_when_coil_is_saturated():
    requested = np.array([.9, 1.])
    bar, valve = reset_water_pressure(requested)
    assert bar == 20
    np.testing.assert_array_equal(valve, requested)
