"""Bounded manual shadow diagnosis, never a score-improvement benchmark."""
from __future__ import annotations
import argparse
import ast
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import time
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
CASES = dict(zip(('fairbanks', 'denver', 'phoenix', 'atlanta', 'singapore'), (
    'building_train_1/fairbanks_1', 'building_train_2/denver_8',
    'building_train_4/phoenix_8', 'building_train_5/atlanta_6', 'building_train_7/singapore_6')))
THREAD_LIMITS = {k: '1' for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
    'NUMBA_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS')}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    temporary.replace(path)


def source_pin():
    names = [p for p in (ROOT/'smart_buildings').rglob('*.py')
             if not {'results', '__pycache__'} & set(p.parts)]
    names += list((ROOT/'team/research/nmindui_20261209').glob('*.py'))
    names += [ROOT/n for n in ('team_tools/r06_shadow.py', 'team_tools/run_r06_shadow.py',
        'team_tools/run_batch.py', 'team_tools/dataset.py', 'pyproject.toml', 'uv.lock',
        'team/research/nmindui_20261209/R06_WITNESS_POLICY_PINS.json')]
    names += list((ROOT/'team/policy').rglob('*.py'))
    pins = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
            for p in sorted(set(names))}
    frozen = json.loads((ROOT/'team/research/nmindui_20261209/R06_WITNESS_POLICY_PINS.json').read_text())
    if any(pins.get(name) != sha for name, sha in frozen['canonical_lf_sha256'].items()):
        raise ValueError('frozen controller source mismatch')
    return pins


def stage_scenario(root, scenario, destination):
    """Copy only known dev inputs; rewrite macros in the copy, never originals."""
    root, destination = Path(root).resolve(), Path(destination).resolve()
    source = root/'smart_buildings/training_scenarios'/scenario
    destination.mkdir(parents=True, exist_ok=False)
    pins = {}
    for name in ('config.gin', 'config.yaml', 'floor_plan.npy', 'zone_map.npy'):
        path = source/name
        pins[path.relative_to(root).as_posix()] = digest(path)
        shutil.copy2(path, destination/name)
    text = (source/'config.gin').read_text(encoding='utf-8')
    for field, target in (('weather_csv_path', 'weather.csv'),
                          ('floor_plan_filepath', 'floor_plan.npy'), ('zone_map_filepath', 'zone_map.npy')):
        pattern = rf'(?m)^(\s*{field}\s*=\s*)([\x22\x27].*[\x22\x27])\s*(?:#.*)?$'
        matches = list(re.finditer(pattern, text))
        if len(matches) != 1:
            raise ValueError('expected one path macro: '+field)
        raw = ast.literal_eval(matches[0][2].replace('\\', '/'))
        original = (root/raw).resolve()
        if not original.is_relative_to(root):
            raise ValueError('input macro escapes source snapshot: '+field)
        pins[original.relative_to(root).as_posix()] = digest(original)
        # Destination floor/map may already have been copied from the same original.
        shutil.copy2(original, destination/target)
        replacement = json.dumps((destination/target).as_posix())
        text = re.sub(pattern, lambda m: m[1]+replacement, text)
    text = re.sub(r'(?m)^(\s*metrics_path\s*=).*$',
                  lambda m: m[1]+' '+json.dumps((destination/'metrics').as_posix()), text)
    (destination/'config.gin').write_text(text, encoding='utf-8')
    return pins


def bounded(maximum):
    def parse(value):
        try:
            number = int(value)
        except ValueError as exc:
            raise argparse.ArgumentTypeError('integer required') from exc
        if not 1 <= number <= maximum:
            raise argparse.ArgumentTypeError(f'expected 1..{maximum}')
        return number
    return parse


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case', choices=(*CASES, 'all'), default='fairbanks')
    p.add_argument('--steps', type=bounded(2016), default=288)
    p.add_argument('--max-samples', type=bounded(1000), default=200)
    p.add_argument('--top-k', type=bounded(10), default=3)
    p.add_argument('--timeout-seconds', type=bounded(1800), default=900)
    p.add_argument('--max-wall-seconds', type=bounded(7200), default=3600)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--_child', action='store_true', help=argparse.SUPPRESS)
    return p


def child(args):
    # Only this explicitly user-launched subprocess imports the official simulator.
    from smart_buildings import evaluate
    from team_tools.r06_shadow import R04ShadowPolicy
    output = args.output.resolve()
    instances = []
    def factory(meta, action_spec=None):
        policy = R04ShadowPolicy(meta, action_spec, max_samples=args.max_samples, top_k=args.top_k)
        instances.append(policy)
        return policy
    old = evaluate.POLICY_MAP
    evaluate.POLICY_MAP = {R04ShadowPolicy.name: factory}
    started, cpu = time.monotonic(), time.process_time()
    error = None
    try:
        building, weather = CASES[args.case].split('/')
        evaluate.main(['--policies', R04ShadowPolicy.name, '--scenarios-dir', str(output/'staged'),
            '--buildings', building, '--weathers', weather, '--steps', str(args.steps),
            '--results-dir', str(output/'results')])
    except BaseException as exc:
        error = type(exc).__name__+': '+str(exc)
        raise
    finally:
        evaluate.POLICY_MAP = old
        receipt = (instances[0].collector.receipt(args.steps) if len(instances) == 1 else
                   {'status': 'INCOMPLETE', 'instances': len(instances)})
        if error:
            receipt.update(status='FAILED', failure=error)
        receipt.update(runtime_wall_s=time.monotonic()-started, process_cpu_s=time.process_time()-cpu)
        write_json(output/'shadow-case.json', receipt)
        with (output/'shadow-samples.jsonl').open('x', encoding='utf-8') as stream:
            if len(instances) == 1:
                for example in instances[0].collector.examples:
                    stream.write(json.dumps(example, allow_nan=False)+'\n')


def export(output):
    with ZipFile(output/'r06-shadow-results.zip', 'x', ZIP_DEFLATED) as archive:
        names = {'shadow-summary.json', 'source-input-pins.json', 'shadow-case.json',
                 'case-receipt.json', 'shadow-samples.jsonl', 'evaluator.log'}
        for path in sorted(output.rglob('*')):
            if path.is_file() and path.name in names:
                archive.write(path, path.relative_to(output).as_posix())


def run(args):
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    selected = list(CASES) if args.case == 'all' else [args.case]
    summary = {'schema': 'r06-shadow-run-v1', 'status': 'RUNNING', 'steps': args.steps,
               'expected_cases': selected, 'cases': [], 'failure': None,
               'purpose': 'diagnosis only, R04 actions; no score or release decision'}
    pins = {'source': {}, 'inputs': {}, 'staged_inputs': {}}
    write_json(output/'shadow-summary.json', summary)
    try:
        pins['source'] = source_pin()
        git = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, check=True,
                             capture_output=True, text=True).stdout.strip()
        pins['git_head'] = git
        pins['runtime'] = {'python': platform.python_version(), 'numpy': importlib.metadata.version('numpy'),
                           'threads': 1, 'workers': 1, 'retries': 0}
        for case in selected:
            remaining = args.max_wall_seconds-(time.monotonic()-started)
            if remaining <= 0:
                raise TimeoutError('total diagnostic budget exhausted')
            folder = output/case
            folder.mkdir()
            attempt = {'case': case, 'scenario': CASES[case], 'status': 'STARTED', 'exit_code': None,
                       'expected_steps': args.steps, 'timeout_budget_s': args.timeout_seconds}
            summary['cases'].append(attempt)
            write_json(output/'shadow-summary.json', summary)
            attempt_started = time.monotonic()
            try:
                inputs = stage_scenario(ROOT, CASES[case], folder/'staged'/CASES[case])
                pins['inputs'].update(inputs)
                pins['staged_inputs'].update({p.relative_to(output).as_posix(): digest(p)
                    for p in (folder/'staged').rglob('*') if p.is_file()})
                write_json(output/'source-input-pins.json', pins)
                remaining = args.max_wall_seconds-(time.monotonic()-started)
                if remaining <= 0:
                    raise TimeoutError('total diagnostic budget exhausted during staging')
                attempt['effective_child_timeout_s'] = min(args.timeout_seconds, remaining)
                command = [sys.executable, '-B', '-m', 'team_tools.run_r06_shadow', '--_child',
                           '--case', case, '--steps', str(args.steps), '--output', str(folder),
                           '--max-samples', str(args.max_samples), '--top-k', str(args.top_k)]
                print(f'SHADOW {case}: {args.steps} steps, R04 actions, log {folder / "evaluator.log"}', flush=True)
                with (folder/'evaluator.log').open('x', encoding='utf-8') as log:
                    result = subprocess.run(command, cwd=ROOT,
                        env={**os.environ, **THREAD_LIMITS, 'PYTHONHASHSEED': '0', 'PYTHONUNBUFFERED': '1', 'MPLBACKEND': 'Agg'},
                        stdout=log, stderr=subprocess.STDOUT, timeout=attempt['effective_child_timeout_s'], check=False)
                attempt['exit_code'] = result.returncode
                receipt = json.loads((folder/'shadow-case.json').read_text(encoding='utf-8'))
                attempt.update(receipt_sha256=digest(folder/'shadow-case.json'), **receipt)
                if (result.returncode or receipt['status'] != 'DIAGNOSTIC_COMPLETE'
                    or receipt.get('expected_steps') != args.steps
                    or receipt.get('exact_action_checks') != args.steps
                    or receipt.get('counts', {}).get('complete_steps') != args.steps
                    or receipt.get('identity_mismatches') != 0 or receipt.get('error_count') != 0):
                    raise RuntimeError('case diagnostic incomplete or invalid: '+case)
            except (Exception, KeyboardInterrupt) as exc:
                attempt['status'] = 'TIMED_OUT' if isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)) else 'FAILED'
                attempt['failure'] = type(exc).__name__+': '+str(exc)
                raise
            finally:
                attempt['attempt_wall_s'] = time.monotonic()-attempt_started
                write_json(folder/'case-receipt.json', attempt)
                write_json(output/'shadow-summary.json', summary)
        if source_pin() != pins['source']:
            raise ValueError('source changed during diagnostic')
        for name, sha in pins['inputs'].items():
            if digest(ROOT/name) != sha:
                raise ValueError('source input changed during diagnostic: '+name)
        for name, sha in pins['staged_inputs'].items():
            if digest(output/name) != sha:
                raise ValueError('staged input changed during diagnostic: '+name)
        summary['status'] = 'DIAGNOSTIC_COMPLETE'
    except (Exception, KeyboardInterrupt) as exc:
        summary['status'] = 'TIMED_OUT' if isinstance(exc, (TimeoutError, subprocess.TimeoutExpired)) else 'FAILED'
        summary['failure'] = type(exc).__name__+': '+str(exc)
    finally:
        summary['runtime_wall_s'] = time.monotonic()-started
        write_json(output/'source-input-pins.json', pins)
        write_json(output/'shadow-summary.json', summary)
        export(output)
    print(summary['status']+' | '+str(output/'shadow-summary.json'), flush=True)
    return 0 if summary['status'] == 'DIAGNOSTIC_COMPLETE' else 2


def main(argv=None):
    args = parser().parse_args(argv)
    if args._child:
        if args.case == 'all':
            raise ValueError('child requires exactly one case')
        child(args)
        return 0
    return run(args)


if __name__ == '__main__':
    raise SystemExit(main())
