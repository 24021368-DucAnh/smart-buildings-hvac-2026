import numpy as np

from team_tools.hvac_heat_trim import persistent_shortfall


def test_trim_tracks_only_persistent_cold_and_decays_on_recovery():
    prior = np.array([0., 0.])
    low = np.array([294., 294.])
    for _ in range(30):
        prior = persistent_shortfall(prior, np.array([291., 295.]), low)
    assert prior[0] == 1.2 and prior[1] == 0
    next_step = persistent_shortfall(prior, np.array([295., 295.]), low)
    assert 0 < next_step[0] < 1.2
