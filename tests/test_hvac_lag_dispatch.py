import numpy as np
import pytest

from team_tools.hvac_adaptive_readback import DispatchTuning
from team_tools.hvac_lag_response import LagResponse
from team_tools.hvac_lag_dispatch import plan_ahu


def test_shorter_horizon_counts_only_one_future_delayed_pulse():
    model = LagResponse(1)
    model.coefficients[0] = [0.0, .1, .4]
    model.previous_heat[0] = 4
    settings = DispatchTuning(horizon=2)
    forecast, gain = model.projection([293], [293], settings.horizon)
    np.testing.assert_allclose(forecast, [294.6])
    np.testing.assert_allclose(gain, [.6])
    with pytest.raises(ValueError):
        DispatchTuning(horizon=0)


def test_pending_heat_is_counted_once_and_survives_no_extra_demand():
    response = LagResponse(1)
    response.coefficients[0] = [0, .1, .4]
    response.previous_heat[:] = 4
    projected, gain = response.projection([293], [293])
    np.testing.assert_allclose(projected, [294.6])
    np.testing.assert_allclose(gain, [1.1])


def test_two_tap_model_identifies_delayed_energy():
    response = LagResponse(2)
    rng = np.random.default_rng(3)
    temperature = np.array([293., 294.])
    older = np.zeros(2)
    for _ in range(320):
        heat = rng.uniform(-3, 3, 2)
        outside = rng.uniform(288, 301, 2)
        response.remember(temperature, outside)
        temperature = temperature + .015 * (outside - temperature)
        temperature += heat * [.15, .37] + older * [.46, .12]
        response.update(temperature, heat)
        older = heat
    np.testing.assert_allclose(response.coefficients[:, 1:], [[.15, .46], [.37, .12]], atol=.025)
    response.reset()
    assert not response.previous_heat.any()


def test_heat_plan_respects_water_limit_and_mixed_comfort():
    result = plan_ahu([292, 299], [294, 299], [.45, .57], [294, 294], [297, 297],
                      [2, 2], 282, 338)
    assert result.run
    assert result.delivered_kw[0] >= 0
    assert result.delivered_kw[1] < 0
    assert np.all((result.damper >= .1) & (result.damper <= 1))
    assert np.all((result.reheat >= 0) & (result.reheat <= 1))


def test_zero_demand_uses_idle_and_infeasible_case_is_finite():
    assert not plan_ahu([295], [295], [.4], [294], [297], [2], 286, 335).run
    result = plan_ahu([275], [275], [.4], [294], [297], [.05], 248, 275)
    assert np.isfinite(result.delivered_kw).all()
