"""Bounded paired development runs; official dynamics/reward, no holdout.

AI-assisted evaluation tooling. R01 attribution: team/research/nmindui_20261209/PROVENANCE.json.
Each invocation is one policy/scenario; output must be new. Short runs are diagnostics.
"""
import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys
import time
import zipfile

for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
            'NUMBA_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[key] = '1'

import numpy as np
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.hydraulic_trim import Team3HydraulicTrimPolicy
from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy
from team.research.nmindui_20261209.earned_hydraulic import Team3EarnedHydraulicPolicy
from team_tools.benchmark import load_suite, scenario_key
from team_tools.run_batch import numeric_source_pin, scenario_input_pin, verify_numeric_pin, atomic_write_json, git_value

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario', required=True)
    parser.add_argument('--policy', choices=('r04', 'hydraulic_trim', 'earned_margin', 'earned_hydraulic'), required=True)
    parser.add_argument('--steps', type=int, choices=(288, 1152, 2016, 8640), default=8640)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--budget-seconds', type=float, default=1800.)
    args = parser.parse_args()
    if args.budget_seconds <= 0:
        parser.error('budget must be positive')
    # Parse help/errors before loading the simulator and its heavy dependencies.
    from smart_buildings import evaluate as official
    os.chdir(ROOT)
    _, pairs = load_suite(ROOT/'configs/benchmark_manifest.yaml', 'dev_small', ROOT)
    pair = next((p for p in pairs if scenario_key(p) == args.scenario), None)
    if pair is None:
        parser.error('only declared DEV-SMALL scenarios are allowed')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    pin = numeric_source_pin()
    for name in ('team_tools/run_batch.py', 'team_tools/benchmark.py', 'team_tools/dataset.py'):
        pin[name] = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    for p in (ROOT/'team/research/nmindui_20261209').glob('*.py'):
        pin[p.relative_to(ROOT).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    pin['team_tools/evaluate_thermoshift.py'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    pin.update(scenario_input_pin(ROOT/'smart_buildings/training_scenarios', [pair]))
    with zipfile.ZipFile(out/'sources.zip', 'x', zipfile.ZIP_DEFLATED) as archive:
        archived = set()
        for name in pin:
            path = Path(name) if Path(name).is_absolute() else ROOT/name
            relative = path.relative_to(ROOT).as_posix()
            if relative not in archived:
                archive.write(path, relative)
                archived.add(relative)
    started, cpu = time.perf_counter(), time.process_time()
    report = dict(status='RUNNING', policy=args.policy, scenario=args.scenario,
                  requested_steps=args.steps, steps=0, source_sha=git_value('rev-parse', 'HEAD'),
                  source_dirty=git_value('status', '--porcelain', '--untracked-files=all'),
                  source_hashes=pin, python=sys.version,
                  packages=sorted(f'{d.metadata["Name"]}=={d.version}' for d in importlib.metadata.distributions()),
                  budget_seconds=args.budget_seconds, warmup_steps=0,
                  scope='development only; short runs are not full scores', daily=[])
    atomic_write_json(out/'run.json', report)
    tracker = None
    try:
        path = ROOT/'smart_buildings/training_scenarios'/args.scenario
        env = official.load_hybrid_environment(path/'config.gin')
        tracker = official.SimulationTracker(env, capture_snapshots=False)
        env.metrics_path = None
        env._occupancy_normalization_constant = 125.0  # same as official evaluator
        meta = official.create_building_meta_data(env, path)
        cls = {'r04': Team3FlowPreservingPressurePolicy,
               'hydraulic_trim': Team3HydraulicTrimPolicy,
               'earned_margin': Team3EarnedMarginPolicy,
               'earned_hydraulic': Team3EarnedHydraulicPolicy}[args.policy]
        policy = cls(meta, env.action_spec())
        tracker.reset()
        with (out/'diagnostics.csv').open('x', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream)
            writer.writerow(['step', 'timestamp', 'reward', 'comfort', 'cost', 'carbon', 'occupancy', 'lead_scale', 'ahu_on', 'water_target'])
            for step in range(args.steps):
                if time.perf_counter()-started > args.budget_seconds:
                    raise TimeoutError('wall budget exhausted')
                obs = tracker.last_obs
                before = obs.copy()
                action = policy.get_action(obs)
                if not np.array_equal(before, obs):
                    raise ValueError('policy mutated observation')
                c, d = action['continuous_action'], action['discrete_action']
                if not np.isfinite(c).all() or (abs(c)>1).any() or not np.isin(d, [0, 1]).all():
                    raise ValueError('invalid action')
                _, reward, terminated, truncated, _ = tracker.step(official.validate_action(action, env.action_spec()))
                if not np.isfinite(reward) or policy.stats.get('guarded_steps', 0):
                    raise ValueError('nonfinite reward or guarded controller fallback')
                rc = tracker.reward_components[-1]
                comfort = -tracker.productivity_weight*rc['normalized_productivity_regret']
                cost = tracker.energy_weight*rc['normalized_energy_cost']
                carbon = tracker.carbon_weight*rc['normalized_carbon_emission']
                if not np.isclose(-reward, comfort+cost+carbon, atol=1e-8):
                    raise ValueError('reward components disagree')
                writer.writerow([step+1, tracker.timestamps[-1], reward, comfort, cost, carbon,
                                 rc['total_occupancy'], policy.lead_scale, int(d[:-1].sum()), float(c[policy.water_slot[0]])])
                report['steps'] = step+1
                if (step+1)%288 == 0:
                    rows = tracker.reward_components[-288:]
                    day = dict(step=step+1, loss=-float(np.mean(tracker.rewards[-288:])),
                               comfort=-tracker.productivity_weight*float(np.mean([r['normalized_productivity_regret'] for r in rows])),
                               lead_scale=policy.lead_scale)
                    report['daily'].append(day)
                    atomic_write_json(out/'run.json', report)
                    stream.flush()
                    print(json.dumps(day), flush=True)
                if terminated or truncated:
                    if step+1 != args.steps:
                        raise ValueError('early termination')
                    break
        verify_numeric_pin(pin)
        summary = official.save_data(tracker, out, args.policy)
        n = summary['total_steps']
        report.update(loss=-summary['total_reward']/n,
                      comfort=-summary['productivity_weight']*summary['total_normalized_productivity_regret']/n,
                      cost=summary['energy_weight']*summary['total_normalized_energy_cost']/n,
                      carbon=summary['carbon_weight']*summary['total_normalized_carbon_emission']/n,
                      diagnostics=policy.experiment_diagnostics(), lead_scale=policy.lead_scale,
                      status='VERIFIED_FULL_CASE' if n == 8640 else 'VERIFIED_DIAGNOSTIC')
    except BaseException as error:
        report.update(status='INTERRUPTED' if isinstance(error, (TimeoutError, KeyboardInterrupt)) else 'FAILED', error=str(error))
        raise
    finally:
        report.update(wall_s=time.perf_counter()-started, cpu_s=time.process_time()-cpu)
        atomic_write_json(out/'run.json', report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('source_hashes', 'packages', 'daily')}), flush=True)


if __name__ == '__main__':
    main()
