"""Targeted plant discontinuities and ownership checks for optional R23 runtime."""
import numpy as np
import pytest

from team.research.nmindui_20261209.expected_regret import Team3ExpectedRegretPolicy
from team.research.nmindui_20261209.expected_regret_fast import (
    Team3FastExpectedRegretPolicy, _explicit_rollout, warm_runtime,
)
from test_nmindui_pressure_trim import _layout


def _case(*, requested_coil=1., other_on=False, run=True):
    meta, _, _ = _layout([[1], [2]])
    policies = [cls(meta) for cls in (Team3ExpectedRegretPolicy, Team3FastExpectedRegretPolicy)]
    temp = np.array([296.]); mass = temp.copy()
    low = temp.copy(); high = np.array([297.])
    max_flow = np.array([2.])
    profiles = np.zeros((2, 12, 5))
    profiles[:, :, 4] = float(run)
    # At the minimum damper, nl=-load and heat=nl+least*(low-supply).
    # Integer temperatures avoid moving the exactly-one-watt boundary.
    p = policies[0]
    least = p.DAMPER_FLOOR*p.AIR_WK*max_flow[0]*np.sqrt(p.PRESSURE_FLOOR/p.DESIGN_PRESSURE)
    load = np.array([least*(temp[0]-285.)-requested_coil])
    for p in policies:
        p.gain[:] = .002; p.coupling[:] = 0.; p.noise[:] = .1
        p.regret_shares[:] = 0.
        if other_on:
            # External demand of two valve units dominates the local demand.
            supply = np.array([285., 285.])
            heat = np.array([0., 2.*p.COIL_WK*(332.-285.)])
            p.applied = [(None, supply, heat)]
    args = (np.array([0]), temp, low, high, load, mass, 285., 332., max_flow, profiles)
    return policies, args


def _compare(policies, args):
    outputs = [p._rollout(*args) for p in policies]
    for index in (0, 2, 3, 4):
        np.testing.assert_allclose(outputs[0][index], outputs[1][index], rtol=3e-13, atol=1e-8)
    assert outputs[0][1].keys() == outputs[1][1].keys()
    for key in outputs[0][1]:
        np.testing.assert_allclose(outputs[0][1][key], outputs[1][1][key], rtol=3e-13, atol=1e-9, err_msg=key)
    return outputs


@pytest.mark.parametrize('requested_coil', [1.-1e-7, 1., 1.+1e-7])
@pytest.mark.parametrize('other_on', [False, True])
def test_one_watt_cutoff_with_and_without_external_pump(requested_coil, other_on):
    policies, args = _case(requested_coil=requested_coil, other_on=other_on)
    outputs = _compare(policies, args)
    expected = requested_coil if other_on or requested_coil > 1. else 0.
    for result in outputs:
        np.testing.assert_allclose(result[1]['coil'], expected, rtol=0., atol=1e-12)
    if other_on:
        other = policies[0]._other_pump(args[0], 332.)
        assert other == (2., 2., True)
        assert outputs[0][1]['coil'].max()/(policies[0].COIL_WK*47.) < other[1]


def test_external_pump_with_local_off_has_zero_incremental_energy():
    policies, args = _case(requested_coil=100., other_on=True, run=False)
    outputs = _compare(policies, args)
    for result in outputs:
        np.testing.assert_array_equal(result[0], 0.)
        np.testing.assert_array_equal(result[1]['run'], 0)
        np.testing.assert_array_equal(result[1]['coil'], 0.)
        np.testing.assert_array_equal(result[1]['conductance'], 0.)


@pytest.mark.parametrize('mode', [np.nextafter(.5, 0.), .5, np.nextafter(.5, 1.)])
def test_explicit_mode_at_half_boundary(mode):
    policies, args = _case(requested_coil=100., other_on=True)
    args[-1][:, :, 4] = mode
    for result in _compare(policies, args):
        np.testing.assert_array_equal(result[1]['run'], int(mode >= .5))
        if mode < .5:
            np.testing.assert_array_equal(result[1]['coil'], 0.)
        else:
            np.testing.assert_allclose(result[1]['coil'], 100., rtol=0., atol=1e-12)


def test_warmup_signature_reused_and_rollout_arrays_do_not_alias():
    warm_runtime()
    signatures = tuple(_explicit_rollout.signatures)
    policies, args = _case(requested_coil=100., other_on=True)
    originals = {index: value.copy() for index, value in enumerate(args) if isinstance(value, np.ndarray)}
    output = policies[1]._rollout(*args)
    assert tuple(_explicit_rollout.signatures) == signatures
    for index, original in originals.items():
        np.testing.assert_array_equal(args[index], original)
        for returned in (*output[1].values(), output[2], output[3], output[4]):
            assert not np.shares_memory(args[index], returned)
    first_temp = output[2].copy()
    first_plan = {key: value.copy() for key, value in output[1].items()}
    assert not np.shares_memory(output[3], output[4])
    output[3][:] = -123.; output[4][:] = -456.
    np.testing.assert_array_equal(output[2], first_temp)
    for key, original in first_plan.items():
        np.testing.assert_array_equal(output[1][key], original)
