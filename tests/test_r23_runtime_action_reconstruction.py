"""Do not feed scalar-kernel last-bit differences into the online learner."""
import numpy as np
import pytest

from test_r23_runtime_divergence import _synthetic


@pytest.mark.parametrize('seed', [19, 25, 26])
def test_issued_physical_plan_is_reconstructed_with_original_numpy(seed):
    _, original, fast, args = _synthetic(seed)
    for _ in range(8):
        plans = [p._dispatch(*args, True) for p in (original, fast)]
        for key in plans[0]:
            np.testing.assert_array_equal(plans[0][key], plans[1][key], err_msg=key)
        assert original.horizon_rng.bit_generator.state == fast.horizon_rng.bit_generator.state


def test_reference_cost_and_plan_remain_bit_identical():
    _, original, fast, args = _synthetic(19)
    base = original._base_plan(*args, True)
    profile = np.broadcast_to(original._seed_controls(base), (1, 12, 5)).copy()
    results = [p._rollout(*args, profile, first_override=base) for p in (original, fast)]
    for index in (0, 2, 3, 4):
        np.testing.assert_array_equal(results[0][index], results[1][index])
