import numpy as np

from team_tools.hvac_dispatch_kernel import fast_plan_ahu
from team_tools.hvac_lag_dispatch import plan_ahu
from team_tools.hvac_lag_response import LagResponse
from team_tools.hvac_response_kernel import FastLagResponse


def test_compiled_search_preserves_reference_choices_and_estimates():
    rng = np.random.default_rng(7)
    for i in range(180):
        n = (1, 4, 13, 32)[i % 4]
        zone = rng.uniform(285, 305, n)
        projection = zone + rng.uniform(-4, 4, n)
        gain = rng.uniform(.16, 1.3, n)
        flow = rng.uniform(.2, 2.4, n)
        cases = (zone, projection, gain, np.full(n, 294.), np.full(n, 297.),
                 flow, rng.uniform(231, 315), rng.uniform(310, 350))
        prices = dict(comfort_weight=(1.0, .35)[i % 2],
                      water_price=(.065, .025)[i % 2], fan_price=.12)
        reference, compiled = plan_ahu(*cases, **prices), fast_plan_ahu(*cases, **prices)
        assert (compiled.run, compiled.pressure_pa, compiled.supply_setpoint_k) == (
            reference.run, reference.pressure_pa, reference.supply_setpoint_k
        )
        for name in ("damper", "reheat", "delivered_kw", "reheat_kw", "estimated_plant_kw"):
            np.testing.assert_allclose(getattr(compiled, name), getattr(reference, name), atol=1e-11)


def test_response_kernel_matches_recursive_model_with_missing_data():
    rng = np.random.default_rng(34)
    models = LagResponse(5), FastLagResponse(5)
    temp = rng.uniform(286, 302, 5)
    for t in range(80):
        heat = rng.uniform(-4, 4, 5)
        for model in models:
            model.remember(temp, 284.)
        temp = temp + rng.uniform(-.8, .8, 5)
        if t % 7 == 0:
            heat[-1] = np.nan
        for model in models:
            model.update(temp, heat)
        for key in ("coefficients", "covariance", "samples", "previous_heat"):
            np.testing.assert_allclose(getattr(models[0], key), getattr(models[1], key), atol=1e-11)
        np.testing.assert_allclose(models[0].projection(temp, 284., 2),
                                   models[1].projection(temp, 284., 2), atol=1e-11)
