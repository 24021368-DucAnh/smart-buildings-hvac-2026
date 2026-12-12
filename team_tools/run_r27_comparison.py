"""Same-source R04/R20/R27 DEV-SMALL comparison. Team 3, AI-assisted."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
import os
import time

from team_tools import run_nmindui_r27 as pair

core = pair.core
R04 = 'team3_flow_pressure_r04'
R20, R27 = pair.POLICIES
POLICIES = (R04, R20, R27)
BUDGET = 10800
TIMEOUT = 1800


@contextmanager
def configured():
    with pair.configured_core():
        core.POLICIES = POLICIES
        core.EXTRA_SOURCE += ('team_tools/run_r27_comparison.py',)
        yield


def jobs(stage):
    # Put larger scenarios first. Isolate the registry for each B02 invocation.
    order = (1, 3, 2, 0, 4)
    return [core.Job(stage / f'arm-{i}-{j}' / f'{stage.name}-{i}{j}',
                     core.ROSTER[i], policy, core.FULL_STEPS)
            for i in order for j, policy in enumerate(POLICIES)]


def run_arm(job, sha, deadline, configure=configured):
    with configure():
        frozen = core.FrozenInputs.capture(True)
        core._require(sha == frozen.sha, 'source changed before launch')
        core._require(time.monotonic() < deadline, 'budget expired')
        stage = job.directory.parent
        stage.mkdir(exist_ok=False)
        args = argparse.Namespace(
            suite=core.SUITE, scenario=job.scenario, policy=job.policy, steps=job.steps,
            manifest=frozen.manifest, scenarios_dir=core.rb.DEFAULT_SCENARIOS,
            experiment_id=job.directory.name, output_root=stage, timeout_seconds=TIMEOUT)
        with core._use_b02(stage, frozen):
            os.environ[core.DIAGNOSTICS_ENV] = str(job.diagnostic)
            code = core._bounded_batch(args, deadline, {})
        core._require(code == 0, f'failed B02 arm {job.directory.name}: {code}')
        frozen.verify()
        pins, _ = core._verified_arm(job, frozen)
        core.rb.atomic_write_json(stage / 'verified.json', pins)
        return pins


def contrast(rows, baseline):
    def mean(policy):
        return sum(rows[case, policy]['loss'] for case in core.ROSTER) / len(core.ROSTER)
    gain = (mean(baseline) - mean(R27)) / mean(baseline)
    deltas = {}
    for case in core.ROSTER:
        base, test = rows[case, baseline], rows[case, R27]
        deltas[case] = {k: test[k] - base[k] for k in
                        ('loss', 'weighted_comfort_loss', 'weighted_cost_loss', 'weighted_carbon_loss')}
        deltas[case]['relative_gain'] = (base['loss'] - test['loss']) / base['loss']
    gates = dict(mean_gain=gain >= .001,
                 loss=all(d['loss'] <= 1e-7 for d in deltas.values()),
                 comfort=all(d['weighted_comfort_loss'] <= 1e-6 for d in deltas.values()),
                 activation=all(rows[k, R27]['diagnostics']['closing_steps'] > 0 for k in core.ROSTER))
    return dict(baseline=baseline, relative_gain=gain, delta=deltas, gates=gates)


def verify(stage, frozen, pins):
    tasks = jobs(stage)
    core._require(len(tasks) == len(pins) == 15, 'expected fifteen arms')
    frozen.verify()
    rows = {}
    for job in tasks:
        _, row = core._verified_arm(job, frozen, previous=pins[job.directory.name])
        rows[job.scenario, job.policy] = row
    assembly = core.assemble([job.directory for job in tasks], frozen.pairs, POLICIES,
                             frozen.manifest_sha, frozen.sha, core.SUITE, frozen.canonical_configs)
    frozen.verify()
    for job in tasks:
        core._require(core._artifact_pins(job) == pins[job.directory.name], 'changed artifact')
    contrasts = [contrast(rows, b) for b in (R04, R20)]
    return dict(status=assembly['status'], source_sha=frozen.sha, steps=core.FULL_STEPS,
                suite=core.SUITE, manifest_sha256=frozen.manifest_sha,
                recommendation=('ELIGIBLE_FOR_REVIEW' if all(all(c['gates'].values())
                                for c in contrasts) else 'KEEP_R04'),
                means={p: assembly['policies'][p]['mean_loss'] for p in POLICIES},
                contrasts=contrasts, pins=pins,
                metrics={s: {p: rows[s, p] for p in POLICIES} for s in core.ROSTER})


def execute(configure, make_jobs, verifier, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--prefix', required=True)
    parser.add_argument('--concurrent', type=int, choices=range(1, 5), default=1)
    args = parser.parse_args()
    start = time.monotonic()
    stage = core.rb.REPO_ROOT / 'artifacts' / 'nmindui-pressure' / core._prefix(args.prefix)
    core._prefix(stage.name + '-00')
    with configure():
        frozen = core.FrozenInputs.capture(True)
        stage.mkdir(parents=True, exist_ok=False)
        pins = {}
        state = dict(source_sha=frozen.sha, concurrent=args.concurrent, status='RUNNING',
                     pins=pins, budget_s=BUDGET, timeout_s=TIMEOUT, retries=0)

        def save():
            state['wall_s'] = time.monotonic() - start
            core.rb.atomic_write_json(stage/'progress.json', state)

        save()
        try:
            with ProcessPoolExecutor(max_workers=args.concurrent) as pool:
                futures = {pool.submit(run_arm, j, frozen.sha, start + BUDGET, configure): j
                           for j in make_jobs(stage)}
                try:
                    for future in as_completed(futures):
                        job = futures[future]
                        pins[job.directory.name] = future.result()
                        print(f'{len(pins)}/{len(futures)} verified {job.scenario} {job.policy}', flush=True)
                        save()
                except BaseException:
                    for future in futures:
                        future.cancel()
                    raise
            result = verifier(stage, frozen, pins)
            core._require(time.monotonic() - start <= BUDGET, 'budget expired')
            result['concurrent_limit'] = args.concurrent
            result['wall_s'] = time.monotonic() - start
            core.rb.atomic_write_json(stage/'comparison.json', result)
            state['status'] = result['status']
            print(result['status'], result['recommendation'], result['means'])
        except BaseException as error:
            state.update(status='FAILED', failure=repr(error))
            raise
        finally:
            save()


def main():
    execute(configured, jobs, verify, __doc__)


if __name__ == '__main__':
    main()
