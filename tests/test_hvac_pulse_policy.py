import numpy as np

from team_tools.hvac_pulse_policy import PulseResponse, plan_pulse


def test_pulse_only_carries_issued_heat_once():
    model = PulseResponse(1)
    model.coefficients[0] = [0, .12, .42]
    model.previous_heat[:] = 3
    projected, gain = model.projection([293.], 293., 2)
    np.testing.assert_allclose(projected[:, 0], [294.26, 294.26])
    np.testing.assert_allclose(gain[:, 0], [.12, .54])


def test_pulse_looks_after_first_step_when_heat_arrives_late():
    result = plan_pulse([293.], [[294.5], [292.]], [[0.], [.6]], [294.], [297.],
                        [2.], 270., 337.)
    assert result.run and result.delivered_kw[0] > 0
    assert 0 <= result.reheat[0] <= 1
