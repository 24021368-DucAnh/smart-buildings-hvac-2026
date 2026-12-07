import numpy as np

from team_tools.hvac_zone_response import ZoneResponse


def test_can_learn_two_different_zone_responses_without_future_data():
    model = ZoneResponse(2)
    temperature = np.array([294.0, 294.0])
    response = np.array([0.12, 0.49])
    for i in range(120):
        outside = 289.0 + i % 6
        demand = np.array([3.0, -3.0]) * (-1) ** i
        model.observe(temperature, outside, demand)
        temperature = temperature + .015 * (outside - temperature) + demand * response
    assert np.allclose(model.coefficients[:, 1], response, atol=.025)


def test_reset_ignores_the_previous_episode_and_stale_command():
    model = ZoneResponse(1)
    model.observe([280], 275, [2])
    model.reset()
    model.observe([303], 315, [0])
    assert model.accepted[0] == 0


def test_cold_or_hot_request_follows_the_zone_band():
    model = ZoneResponse(3)
    demand = model.demand([290, 295, 301], 295, [294] * 3, [297] * 3)
    assert demand[0] > 0 and demand[1] == 0 and demand[2] < 0
