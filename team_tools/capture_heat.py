"""Capture/replay M46 traces for the fixed R40 comparison. One scenario per process."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'NUMBA_NUM_THREADS',
            'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
import yaml
from team_tools.measurements import check, digest, read
from team_tools.residual_heat import replay, report
from team_tools.run_nmindui_pressure import ROSTER

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'artifacts/hourly/extended'
TRAIN = ROOT / 'smart_buildings/training_set.yaml'
SEEN = ROSTER + ('building_train_8/fairbanks_8', 'building_train_8/denver_6')
ALL = [r['building']+'/'+r['weather'] for r in yaml.safe_load(TRAIN.read_text())['scenarios']]
ORDER = list(SEEN) + [s for s in ALL if s not in SEEN]
check(len(ORDER) == len(set(ALL)) == 30 and set(ORDER) == set(ALL), 'unexpected roster')


def capture(i):
    from smart_buildings import evaluate as ev
    from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy

    case = ORDER[i]
    src = ROOT/'smart_buildings/training_scenarios'/case
    folder = BASE/f'M46-{i}'
    folder.mkdir(exist_ok=False, parents=True)
    revision = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
    check(not subprocess.check_output(['git','status','--porcelain'], cwd=ROOT), 'dirty tree')
    def pins():
        files = [src/k for k in ('config.gin','config.yaml','floor_plan.npy','zone_map.npy')]
        files += list((ROOT/'team/research/nmindui_20261209').glob('*.py'))
        files += [Path(__file__).resolve(), TRAIN, ROOT/'smart_buildings/evaluate.py',
                  ROOT/'team_tools/residual_heat.py']
        return {str(p.relative_to(ROOT)):digest(p) for p in sorted(files)}
    initial = pins()
    actions = hashlib.sha256()
    trace, clock = [], []

    class Observed(Team3RecoveryPolicy):
        def get_action(self, obs):
            hour, _ = self._clock(obs)
            action = super().get_action(obs)
            check(not self.stats.get('guarded_steps'), 'controller fallback')
            for key in ('continuous_action','discrete_action'):
                check(np.isfinite(action[key]).all(), 'action')
                actions.update(action[key].tobytes())
            estimate, _, _, reading = self.debug
            innovation = self.innovation if self.innovation is not None else np.zeros(self.nz)
            if len(self.applied) > 1:
                g, _, q, mode, _ = self.applied[-2]
            else:
                g = q = np.zeros(self.nz)
                mode = False
            trace.append(np.stack([reading, estimate, innovation, g, q, self.noise]))
            clock.append([hour, int(mode), float(obs[self.count_col]), int(obs[self.now_col])])
            return action

    env = ev.load_hybrid_environment(src/'config.gin')
    tracker = ev.SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
    env.metrics_path = None
    env._occupancy_normalization_constant = 125.0
    policy = Observed(ev.create_building_meta_data(env,src), env.action_spec())
    result = ev.run_policy(env,tracker,policy,8640)
    check(result['num_steps'] == len(trace) == len(tracker.occupancy) == 8640, 'steps')
    check(np.isfinite(trace).all() and np.isfinite(clock).all() and initial == pins(), 'pins or data')
    file = folder/'trace.npz'
    np.savez_compressed(file, trace=np.array(trace), clock=np.array(clock),
                        comfort=policy.comfort, zone_ahu=policy.zone_ahu, zone_names=policy.zones)
    record = dict(arm='M46', steps=8640, case=case, revision=revision, source=initial,
                  occupied=int(np.count_nonzero(np.asarray(tracker.occupancy)>0)),
                  action_hash=actions.hexdigest(), logs={'trace.npz':digest(file)})
    (folder/'result.json').write_text(json.dumps(record,indent=2,allow_nan=False))
    print('DONE', i, case, flush=True)


def aggregate(out):
    rows, cases = [], []
    for i in range(7,30):
        folder = BASE/f'M46-{i}'
        r = read(folder/'result.json')
        check(r['case'] == ORDER[i] and r['steps'] == 8640 and r['arm'] == 'M46', 'case')
        check(all(digest(ROOT/k) == h for k,h in r['source'].items()), 'source')
        path = folder/'trace.npz'
        check(digest(path) == r['logs']['trace.npz'], 'trace')
        with np.load(path) as data:
            check(len(data['clock']) == 8640, 'trace length')
            a = replay(data, True)
        rows.append(a)
        cases.append(dict(case=r['case'], occupied=r['occupied'], revision=r['revision'],
                          trace_sha256=digest(path), actions=r['action_hash'], **report(a)))
    summary = report(np.vstack(rows))
    print(summary)
    for key in ('mae','rmse'):
        d = [c['all'][key][-1]-c['all'][key][0] for c in cases]
        print(key, 'better/equal/worse', sum(x < 0 for x in d), d.count(0), sum(x > 0 for x in d))
    result = dict(order=['hold','R38','R39','pooled','contextual'], cases=cases, pooled=summary)
    with out.open('x') as stream:
        print(json.dumps(result, indent=2, allow_nan=False), file=stream)


def launch(i):
    with (BASE/f'case-{i}.log').open('x') as log:
        subprocess.run([sys.executable,'-B','-u','-m','team_tools.capture_heat','--case',str(i)],
                       cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=3000)
    print('complete', i, ORDER[i], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--case', type=int, choices=range(30))
    action.add_argument('--batch', nargs='+', type=int, choices=range(30))
    action.add_argument('--report', type=Path)
    parser.add_argument('--workers', type=int, choices=range(1,5), default=4)
    args = parser.parse_args()
    if args.case is not None:
        capture(args.case)
    elif args.report:
        aggregate(args.report)
    else:
        BASE.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(args.workers) as pool:
            list(pool.map(launch,args.batch))
