"""R28 diagnostic wrapper only."""
from types import SimpleNamespace
import numpy as np
import pytest

from team.evaluate_r28_trace import traced, Team3ClosingStepPolicy, Team3EarnedMarginPolicy
from team_tools.run_r28_trace import check_trace, core
from test_closing_step import sample, equal_actions


@pytest.mark.parametrize("parent", [Team3ClosingStepPolicy, Team3EarnedMarginPolicy])
def test_clone_and_binding(tmp_path, parent):
    meta, first = sample(10)
    p = traced(parent)(meta)
    clean = parent(meta)
    for obs in (first, sample(5)[1]):
        equal_actions(p.get_action(obs), clean.get_action(obs))
    assert len(p.frames) == 2 and not p.mismatch
    path = tmp_path/"trace.npz"
    p.dump(path)
    j = SimpleNamespace(diagnostic=tmp_path/"diagnostics.json", steps=2)
    metrics = {"diagnostics": p.experiment_diagnostics()}
    assert check_trace(j, metrics) == p.pin
    with np.load(path, allow_pickle=False) as z:
        assert z["seen"].shape == (2, 3)
        assert z["action"][-1].any() == (parent is Team3EarnedMarginPolicy)
    path.write_bytes(b"changed")
    with pytest.raises(core.BenchmarkError):
        check_trace(j, metrics)
    p.reset()
    assert not p.frames and p.k == p.reference.k == 0
    equal_actions(p.get_action(first), parent(meta).get_action(first))


def test_reject_action_mismatch(tmp_path):
    meta, obs = sample(10)
    p = traced(Team3ClosingStepPolicy)(meta)
    p.get_action(obs)
    p.mismatch = 1
    with pytest.raises(ValueError):
        p.dump(tmp_path/"bad.npz")


def test_align_permuted_sensor_lag_and_reject_drift():
    from team_tools.report_r28_trace import align
    sensor = np.arange(30.).reshape(10, 3)
    seen = np.vstack((sensor[0], sensor[:-1, [2, 0, 1]]))
    mapping, error = align(seen, sensor)
    assert list(mapping) == [2, 0, 1] and error == 0
    seen[3, 0] += .01
    with pytest.raises(ValueError):
        align(seen, sensor)
