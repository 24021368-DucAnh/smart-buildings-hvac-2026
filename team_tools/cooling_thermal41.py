"""Post-hoc Atlanta cooling ablation on the same controller, leaving closing unchanged."""
import copy
import hashlib
import json
import os
import sys
from pathlib import Path

for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
            'NUMBA_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[key] = '1'
import numpy as np
from team.research.nmindui_20261209.conformal_thermal_mpc import Team3ConformalThermalMPCPolicy
from team_tools.audit_thermal41 import ROOT, ROSTER, KEYS, verify, check, digest, compare, series

INDEX = 3
FOLDER = ROOT/'artifacts/thermal41'
ARMS = ('no_residual', 'no_quantile', 'neither')


class CoolingProbe(Team3ConformalThermalMPCPolicy):
    def _cool_schedule(self, *args):
        shadow = copy.copy(self)
        if self.arm in ('no_residual', 'neither'):
            shadow._predict_ml = lambda *xs: self._predict_ml(*xs[:-1], False)
        if self.arm in ('no_quantile', 'neither'):
            shadow.learner = copy.copy(self.learner)
            shadow.learner.q_plus = self.noise
        return Team3ConformalThermalMPCPolicy._cool_schedule(shadow, *args)

    def get_action(self, obs):
        action = super().get_action(obs)
        check(not self.stats.get('guarded_steps'), 'fallback')
        for key in ('continuous_action', 'discrete_action'):
            check(np.isfinite(action[key]).all(), 'action')
            self.actions.update(action[key].tobytes())
        return action


def run(arm):
    from smart_buildings import evaluate as ev
    check(arm in ARMS, 'arm')
    folder = FOLDER/'cooling'/arm
    folder.mkdir(parents=True, exist_ok=False)
    record, original, pins, _ = verify(FOLDER/'runs/dev', INDEX, 'R41')
    source = ROOT/'smart_buildings/training_scenarios'/ROSTER[INDEX]
    env = ev.load_hybrid_environment(source/'config.gin')
    tracker = ev.SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
    env.metrics_path = None
    env._occupancy_normalization_constant = 125.0
    meta = ev.create_building_meta_data(env, source)
    agent = CoolingProbe(meta, env.action_spec())
    agent.arm = arm
    agent.actions = hashlib.sha256()
    result = ev.run_policy(env, tracker, agent, 8640)
    check(result['num_steps'] == agent.k == 8640, 'steps')
    info = ev.save_data(tracker, folder, arm)
    info['num_ahus'] = len(meta['ahu_zone_assignments'])
    summary = folder/arm/'summary.json'
    summary.write_text(json.dumps(info, allow_nan=False, indent=2))
    metrics = dict(loss=-info['total_reward']/8640, diagnostics=agent.experiment_diagnostics())
    for name, weight, value, sign in (
        ('comfort','productivity','productivity_regret',-1),
        ('cost','energy','energy_cost',1),
        ('carbon','carbon','carbon_emission',1)):
        metrics[f'weighted_{name}_loss'] = sign*info[weight+'_weight']*info['total_normalized_'+value]/8640
    rows, _ = series(summary, metrics)
    compare(original, rows)
    check(all(digest(ROOT/k)==v for k,v in pins.items()), 'changed inputs')
    check(agent.learner.invalid_steps == 0 and agent.learner.transitions == 8638, 'misaligned')
    values = [metrics[k] for k in KEYS]
    output = dict(arm=arm, case=ROSTER[INDEX], steps=agent.k, occupied=sum(c[0]>0 for c,_ in rows.values()),
                  guarded=agent.stats.get('guarded_steps',0), probe_sha256=digest(Path(__file__)),
                  actions=agent.actions.hexdigest(), order=KEYS, values=values,
                  deferred=agent.precool_deferred, closed=agent.coast_closed_ahus,
                  R41_minus=[x-y for x,y in zip(record['values'], values, strict=True)],
                  logs={p.name:digest(p) for p in summary.parent.iterdir() if p.is_file()})
    (folder/'result.json').write_text(json.dumps(output, allow_nan=False, indent=2))
    print(arm, values, agent.precool_deferred, flush=True)


if __name__ == '__main__':
    run(sys.argv[1])
