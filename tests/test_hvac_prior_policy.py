import numpy as np

from team_tools.hvac_prior_policy import PriorZoneResponse, room_prior


def test_geometry_weights_exposure_and_uses_median_for_missing_rooms():
    profile = dict(median=.001, intercept=.0005, slope=.02)
    results = room_prior(["VAV_1", "VAV_2", "VAV_3"], {"room_1": (50, .25), "room_2": (70, 0)}, profile)
    np.testing.assert_allclose(results, [.0055, .0005, .001])


def test_adaptive_reset_restores_per_room_prior_and_changes_cold_start_demand():
    p = PriorZoneResponse([.001, .01])
    delta = p.demand([294.,294.], [255.,255.], [294.,294.], [297.,297.])
    assert 0 < delta[0] < delta[1]
    p.coefficients[:, 0] = .05
    p.reset()
    np.testing.assert_allclose(p.coefficients[:, 0], [.001, .01])
