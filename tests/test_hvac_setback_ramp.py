import numpy as np

from team_tools.hvac_setback_ramp import recovery_depth


def cyclic(value, period):
    angle = value * 2 * np.pi / period
    return np.sin(angle), np.cos(angle)


def test_recovery_ramps_on_workday_morning():
    results = [recovery_depth(*cyclic(hour, 24), *cyclic(3, 7), 6)
               for hour in (1, 2, 3, 4, 5, 6, 18)]
    np.testing.assert_allclose(results, [4, 4, 8/3, 4/3, 0, 0, 4], atol=1e-10)


def test_weekend_morning_keeps_setback():
    assert recovery_depth(*cyclic(4, 24), *cyclic(6, 7), 6) == 4
    assert recovery_depth(float("nan"), 1, 0, 1, 6) == 0
