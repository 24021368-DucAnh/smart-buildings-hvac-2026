"""R04/fast R23 evaluator, with original R23 lockstep diagnostics.

Only the accelerated action reaches the simulator. The original controller
observes the same inputs for source-bound action/RNG parity and CPU timing.
This extra verification cost is NOT present in the competition notebook.
"""
from __future__ import annotations

import atexit
import os
from pathlib import Path
import time

import numpy as np

from team import evaluate_nmindui as diagnostics
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.expected_regret import Team3ExpectedRegretPolicy
from team.research.nmindui_20261209.expected_regret_fast import Team3FastExpectedRegretPolicy

HELPER = 'team.evaluate_nmindui_r23_fast'


class CheckedFastPolicy(Team3FastExpectedRegretPolicy):
    def __init__(self, meta, action_spec=None):
        self.reference = Team3ExpectedRegretPolicy(meta, action_spec)
        super().__init__(meta, action_spec)

    def reset(self):
        super().reset()
        self.reference.reset()
        self.runtime_action_steps = self.runtime_action_mismatches = 0
        self.runtime_discrete_mismatches = self.runtime_rng_mismatches = 0
        self.runtime_warm_mismatches = self.runtime_learner_mismatches = self.runtime_applied_mismatches = 0
        self.runtime_max_action_abs_error = 0.
        self.runtime_reference_cpu_s = self.runtime_fast_cpu_s = 0.
        self.runtime_reference_wall_s = self.runtime_fast_wall_s = 0.
        self.runtime_fast_max_wall_s = 0.

    def get_action(self, observation):
        wall = time.perf_counter(); cpu = time.process_time()
        original = self.reference.get_action(observation)
        self.runtime_reference_cpu_s += time.process_time()-cpu
        self.runtime_reference_wall_s += time.perf_counter()-wall
        wall = time.perf_counter(); cpu = time.process_time()
        action = super().get_action(observation)
        self.runtime_fast_cpu_s += time.process_time()-cpu
        elapsed = time.perf_counter()-wall
        self.runtime_fast_wall_s += elapsed
        self.runtime_fast_max_wall_s = max(self.runtime_fast_max_wall_s, elapsed)
        self.runtime_action_steps += 1
        if any(not np.array_equal(action[key], original[key]) for key in action):
            self.runtime_action_mismatches += 1
        if not np.array_equal(action['discrete_action'], original['discrete_action']):
            self.runtime_discrete_mismatches += 1
        self.runtime_max_action_abs_error = max(self.runtime_max_action_abs_error,
            float(np.max(np.abs(action['continuous_action']-original['continuous_action']), initial=0.)))
        if self.horizon_rng.bit_generator.state != self.reference.horizon_rng.bit_generator.state:
            self.runtime_rng_mismatches += 1
        if (self.horizon_warm.keys() != self.reference.horizon_warm.keys()
                or any(not np.array_equal(value, self.reference.horizon_warm[key])
                       for key, value in self.horizon_warm.items())):
            self.runtime_warm_mismatches += 1
        if any(not np.array_equal(getattr(self, key), getattr(self.reference, key))
               for key in ('gain', 'coupling', 'noise', 'load', 'mass', 'last_flow')):
            self.runtime_learner_mismatches += 1
        if (len(self.applied) != len(self.reference.applied)
                or (self.applied and any(not np.array_equal(x, y)
                                        for x, y in zip(self.applied[-1], self.reference.applied[-1])))):
            self.runtime_applied_mismatches += 1
        return action

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), **{
            name: value for name, value in vars(self).items() if name.startswith('runtime_')
        }}


POLICY_MAP = {policy.name: diagnostics._instrument(policy)
              for policy in (Team3FlowPreservingPressurePolicy, CheckedFastPolicy)}


def _write_diagnostics(path):
    previous = diagnostics.HELPER; diagnostics.HELPER = HELPER
    try:
        diagnostics._write_diagnostics(path)
    finally:
        diagnostics.HELPER = previous


def main():
    path = Path(os.environ[diagnostics.DIAGNOSTICS_ENV])
    if path.exists() or (path.parent/'results').exists():
        raise FileExistsError('experimental evaluator requires a new results directory')
    diagnostics._instances.clear(); atexit.register(_write_diagnostics, path)
    original = diagnostics.evaluate.POLICY_MAP
    diagnostics.evaluate.POLICY_MAP = POLICY_MAP
    try:
        diagnostics.evaluate.main()
    finally:
        diagnostics.evaluate.POLICY_MAP = original


if __name__ == '__main__':
    main()
