"""Post-hoc same-state closing decisions. No counterfactual is applied to the simulator."""
import copy
import hashlib
import itertools
import json
import os
from pathlib import Path

for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
            'NUMBA_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[key] = '1'
import numpy as np

from team.research.nmindui_20261209.conformal_thermal_mpc import Team3ConformalThermalMPCPolicy
from team_tools.audit_thermal41 import ROOT, ROSTER, verify, check, digest


class Probe(Team3ConformalThermalMPCPolicy):
    """Reuse production decision code on copies. Inspect all closing checks."""

    def reset(self):
        super().reset()
        self.probes = []
        self.actions = hashlib.sha256()

    def get_action(self, obs):
        action = super().get_action(obs)
        check(not self.stats.get('guarded_steps'), 'fallback')
        for field in ('continuous_action', 'discrete_action'):
            self.actions.update(action[field].tobytes())
        return action

    def _should_coast_close(self, group, *args):
        actual = super()._should_coast_close(group, *args)
        decisions = {}
        for residual, upper, leak in itertools.product((0, 1), repeat=3):
            shadow = copy.copy(self)
            shadow.learner = copy.copy(self.learner)
            if not residual:
                shadow._predict_ml = lambda *xs: self._predict_ml(*xs[:-1], False)
            if not upper:
                shadow.learner.q_plus = self.noise
            if not leak:
                shadow.learner.theta = self.learner.theta.copy()
                shadow.learner.theta[:, 2] = 0.
                # The residual still uses the original exterior-temperature coefficient.
                if residual:
                    shadow._predict_ml = self._predict_ml
            key = f'{residual}{upper}{leak}'
            decisions[key] = bool(Team3ConformalThermalMPCPolicy._should_coast_close(shadow, group, *args))
        check(decisions['111'] == actual, 'production decision mismatch')
        self.probes.append(dict(step=int(self.k), ahu=int(self.zone_ahu[group[0]]), off=decisions))
        return actual


def inspect_case(i=2):
    from smart_buildings import evaluate as ev
    root = ROOT/'artifacts/thermal41/runs/dev'
    reference, rows, _, events = verify(root, i, 'R41')
    base, base_rows, _, other_events = verify(root, i, 'PHYS')
    from team_tools.measurements import compare
    compare(base_rows, rows)
    source = ROOT/'smart_buildings/training_scenarios'/ROSTER[i]
    env = ev.load_hybrid_environment(source/'config.gin')
    tracker = ev.SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
    env.metrics_path = None
    env._occupancy_normalization_constant = 125.0
    meta = ev.create_building_meta_data(env, source)
    agent = Probe(meta, env.action_spec())
    result = ev.run_policy(env, tracker, agent, 8640)
    check(result['num_steps'] == agent.k == 8640, 'steps')
    check(agent.actions.hexdigest() == reference['actions'], 'changed action sequence')
    check(len(agent.probes) == reference['coast_checks'], 'check count')
    counts = [0]*8640
    times = list(rows)
    for r in agent.probes:
        t = r['step']
        counts[t] += r['off']['111']
        r['after_step'] = times[t].isoformat()
        r['actual_on_R41'] = events[t][-1]
        r['actual_on_PHYS'] = other_events[t][-1]
    check(counts == [row[3] for row in events], 'counter alignment')
    return dict(case=ROSTER[i], probe_sha256=digest(Path(__file__)), actions=reference['actions'],
                physics_actions=base['actions'], checked=len(agent.probes),
                bit_order=['Hedge residual','upper quantile','learned exterior leak'],
                changed=[r for r in agent.probes if len(set(r['off'].values()))>1])


if __name__ == '__main__':
    data = inspect_case()
    with (ROOT/'artifacts/thermal41/phoenix.json').open('x') as stream:
        print(json.dumps(data, indent=2, allow_nan=False), file=stream)
    print(data['checked'], len(data['changed']))
