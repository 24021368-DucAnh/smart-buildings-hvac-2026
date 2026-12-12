"""Bounded synthetic audit of numerical differences before CEM amplification."""
import numpy as np

from team.research.nmindui_20261209.expected_regret import Team3ExpectedRegretPolicy
from team.research.nmindui_20261209.expected_regret_fast import Team3FastExpectedRegretPolicy
from test_nmindui_pressure_trim import _layout


def _synthetic(seed):
    rng = np.random.default_rng(seed)
    zones = (3, 9, 31)[seed % 3]
    meta, obs, _ = _layout([list(range(1, zones+1)), [zones+1]])
    original = Team3ExpectedRegretPolicy(meta)
    fast = Team3FastExpectedRegretPolicy(meta)
    temp = rng.uniform(293.5, 296.5, zones)
    mass = temp+rng.uniform(-3., 3., zones)
    load = rng.uniform(-200., 200., zones)
    gain = rng.uniform(.0002, .002, zones+1)
    tie = rng.uniform(2., 30., zones+1)
    noise = rng.uniform(.03, .15, zones+1)
    flow = rng.uniform(.01, 2., zones+1)
    for p in (original, fast):
        p.gain[:] = gain; p.coupling[:] = tie; p.noise[:] = noise; p.last_flow[:] = flow
        p._targets(obs, np.full(zones+1, 294.), 12., 0)
        p.horizon_active = True
        p.regret_shares[:] = 1./(zones+1)
    args = (np.arange(zones), temp, np.full(zones, 293.15), np.full(zones, 297.15),
            load, mass, float(rng.uniform(260., 310.)), float(rng.uniform(300., 345.)),
            rng.uniform(.5, 3., zones))
    return rng, original, fast, args


def test_randomized_active_dispatch_and_admissibility_audit():
    dispatch_drift = rng_drift = admissibility_drift = selected = 0
    max_cost_error = max_state_error = max_action_error = 0.
    for seed in range(80):
        rng, original, fast, args = _synthetic(seed)
        profiles = rng.uniform(0., 1., (32, 12, 5))
        profiles[:, :, 3] *= .5
        profiles[:, :, 4] = profiles[:, :, 4] >= .5
        base = original._base_plan(*args, True)
        reference_profile = np.broadcast_to(original._seed_controls(base), (1, 12, 5)).copy()
        reference = original._rollout(*args, reference_profile, first_override=base)
        results = [p._rollout(*args, profiles) for p in (original, fast)]
        max_cost_error = max(max_cost_error, float(np.max(np.abs(results[0][0]-results[1][0]))))
        for index in (2, 3, 4):
            max_state_error = max(max_state_error, float(np.max(np.abs(results[0][index]-results[1][index]))))
            np.testing.assert_allclose(results[0][index], results[1][index], rtol=3e-13, atol=1e-8)
        np.testing.assert_allclose(results[0][0], results[1][0], rtol=3e-13, atol=1e-8)
        allowed = [p._admissible(*args[:6], result, reference)
                   for p, result in zip((original, fast), results)]
        admissibility_drift += int(not np.array_equal(*allowed))
        np.testing.assert_array_equal(*allowed)
        plans = [p._dispatch(*args, True) for p in (original, fast)]
        selected += original.horizon_selected
        changed = any(not np.array_equal(plans[0][key], plans[1][key]) for key in plans[0])
        dispatch_drift += int(changed)
        rng_drift += int(original.horizon_rng.bit_generator.state != fast.horizon_rng.bit_generator.state)
        for key in plans[0]:
            max_action_error = max(max_action_error, float(np.max(np.abs(plans[0][key]-plans[1][key]))))
            np.testing.assert_allclose(plans[0][key], plans[1][key], rtol=3e-13, atol=1e-8, err_msg=f'{seed}: {key}')
        assert original.horizon_rng.bit_generator.state == fast.horizon_rng.bit_generator.state
        if changed:
            print('dispatch_drift_seed', seed, 'keys', [key for key in plans[0]
                  if not np.array_equal(plans[0][key], plans[1][key])])
    print('AUDIT', dict(selected=selected, dispatch_drift=dispatch_drift, rng_drift=rng_drift,
          admissibility_drift=admissibility_drift, max_cost_error=max_cost_error,
          max_state_error=max_state_error, max_action_error=max_action_error))


def test_same_state_repeated_active_dispatch_audit():
    _, original, fast, args = _synthetic(19)
    first_plan_drift = first_rng_drift = None
    max_error = 0.
    for tick in range(160):
        plans = [p._dispatch(*args, True) for p in (original, fast)]
        if any(not np.array_equal(plans[0][key], plans[1][key]) for key in plans[0]):
            if first_plan_drift is None:
                first_plan_drift = tick
        if original.horizon_rng.bit_generator.state != fast.horizon_rng.bit_generator.state:
            if first_rng_drift is None:
                first_rng_drift = tick
        for key in plans[0]:
            max_error = max(max_error, float(np.max(np.abs(plans[0][key]-plans[1][key]))))
            np.testing.assert_allclose(plans[0][key], plans[1][key], rtol=3e-13, atol=1e-8, err_msg=f'{tick}: {key}')
        assert original.horizon_rng.bit_generator.state == fast.horizon_rng.bit_generator.state
        for group in original.horizon_warm:
            np.testing.assert_array_equal(original.horizon_warm[group], fast.horizon_warm[group])
    print('REPEATED', dict(first_plan_drift=first_plan_drift, first_rng_drift=first_rng_drift,
          max_plan_error=max_error))
