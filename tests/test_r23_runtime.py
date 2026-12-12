"""Numerical and controller regressions for the optional R23 runtime variant."""
import math

import numpy as np
import pytest

from team.research.nmindui_20261209.expected_regret import (
    Team3ExpectedRegretPolicy, gaussian_shortfall,
)
from team.research.nmindui_20261209.expected_regret_fast import (
    Team3FastExpectedRegretPolicy, fast_gaussian_shortfall,
)
from test_nmindui_pressure_trim import _layout


def test_risk_matches_reference_at_knees_tails_and_zero_variance():
    rng = np.random.default_rng(71)
    mean = np.concatenate((np.linspace(260., 330., 701), rng.uniform(287., 304., 500)))[:, None]
    sigma = np.array([0., 1e-14, 1e-12, 1e-11, .001, .1, 1., 8.])[None, :]
    expected = gaussian_shortfall(mean, sigma, 293.15, 297.15)
    actual = fast_gaussian_shortfall(mean, sigma, 293.15, 297.15)
    np.testing.assert_allclose(actual, expected, rtol=3e-13, atol=3e-14)
    assert np.isfinite(actual).all() and (actual >= 0.).all()


@pytest.mark.parametrize('sigma', [-1., np.nan, np.inf])
def test_fast_risk_keeps_public_input_validation(sigma):
    with pytest.raises(ValueError):
        fast_gaussian_shortfall(np.array([295.]), sigma, 293., 297.)


@pytest.mark.parametrize('regret,horizon', [(True, True), (False, True), (True, False)])
def test_repeated_dispatch_matches_actions_rng_warm_state_and_reset(regret, horizon):
    meta, obs, _ = _layout([[1, 2, 3], [4, 5]])
    policies = [cls(meta, regret_enabled=regret, horizon_enabled=horizon)
                for cls in (Team3ExpectedRegretPolicy, Team3FastExpectedRegretPolicy)]
    for reset in range(2):
        for p in policies:
            p.reset(); p.gain[:] = .002; p.coupling[:] = 10.
        for tick in range(12):
            temp = np.array([293., 295., 295.5]) + .01*math.sin(tick)
            plans = []
            for p in policies:
                lo, hi, _, _ = p._targets(obs, np.full(5, 294.), 12.+tick/12., 0)
                args = (np.arange(3), temp, lo[:3], hi[:3], np.array([-100., 0., 0.]),
                        temp.copy(), 260., 332., np.full(3, 2.), True)
                plans.append(p._dispatch(*args))
            assert plans[0].keys() == plans[1].keys()
            for key in plans[0]:
                np.testing.assert_array_equal(plans[0][key], plans[1][key], err_msg=key)
            assert policies[0].horizon_rng.bit_generator.state == policies[1].horizon_rng.bit_generator.state
            for key in policies[0].horizon_warm:
                np.testing.assert_array_equal(policies[0].horizon_warm[key], policies[1].horizon_warm[key])


@pytest.mark.parametrize('zones', [1, 3, 31])
def test_fused_rollout_matches_all_reference_outputs(zones):
    rng = np.random.default_rng(27)
    meta, obs, _ = _layout([list(range(1, zones+1))])
    policies = [cls(meta) for cls in (Team3ExpectedRegretPolicy, Team3FastExpectedRegretPolicy)]
    temp = rng.uniform(290., 300., zones)
    mass = temp+rng.uniform(-2., 2., zones)
    load = rng.uniform(-500., 300., zones)
    profiles = rng.uniform(0., 1., (32, 12, 5)); profiles[:, :, 3] *= .5
    profiles[:, :, 4] = profiles[:, :, 4] >= .5
    outputs = []
    for p in policies:
        p.gain[:] = rng.uniform(.0002, .003, zones) if not outputs else policies[0].gain
        p.coupling[:] = 10.; p.noise[:] = .1
        lo, hi, _, _ = p._targets(obs, temp, 12., 0)
        outputs.append(p._rollout(np.arange(zones), temp, lo, hi, load, mass, 280., 332.,
                                  np.full(zones, 2.), profiles))
    for index in (0, 2, 3, 4):
        np.testing.assert_allclose(outputs[0][index], outputs[1][index], rtol=3e-13, atol=1e-8)
    for key in outputs[0][1]:
        np.testing.assert_allclose(outputs[0][1][key], outputs[1][1][key], rtol=3e-13, atol=1e-9, err_msg=key)
    assert policies[1].runtime_fused_rollouts == 1
