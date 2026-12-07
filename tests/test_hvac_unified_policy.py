import numpy as np

from team_tools.hvac_unified_policy import ThermalRegime, setback_observation


def test_regime_uses_mixed_air_and_hysteresis():
    mode = ThermalRegime()
    assert mode.update(294, 236, 294) == "extreme"
    for _ in range(2):
        assert mode.update(294, 266, 294) == "extreme"
    assert mode.update(294, 266, 294) == "heating"
    assert mode.update(294, 305, 294) == "heating"
    assert mode.update(294, 305, 294) == "heating"
    assert mode.update(294, 305, 294) == "warm"
    mode.reset()
    assert mode.update(294, 305, 294) == "warm"


def test_setback_is_causal_and_does_not_mutate_caller_observation():
    source = np.array([289., 286., 299., 0., 0.], dtype=np.float32)
    source.flags.writeable = False
    result = setback_observation(source, [0, 1], empty=True, comfort_or_soon=False)
    np.testing.assert_array_equal(result, [285., 285., 299., 0., 0.])
    np.testing.assert_array_equal(source, [289., 286., 299., 0., 0.])
    assert setback_observation(source, [0, 1], empty=False, comfort_or_soon=False) is source
    assert setback_observation(source, [0, 1], empty=True, comfort_or_soon=True) is source
