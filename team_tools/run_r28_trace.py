"""Run the fixed R20/R27 closing step comparison through B02."""

from __future__ import annotations

from contextlib import contextmanager
from concurrent.futures import ProcessPoolExecutor, as_completed
import time
import argparse
import os

from team_tools import run_nmindui_pressure as core


BASELINE = "team3_earned_margin_r20"
CANDIDATE = "team3_closing_step_r27"
POLICIES = (BASELINE, CANDIDATE)
HELPER = "team.evaluate_r28_trace"
BOOTSTRAP = core.rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')",
)
EXTRA_SOURCE = ("team/evaluate_r28_trace.py", "team_tools/run_r28_trace.py")


@contextmanager
def configured_core():
    """Scope R27 policy names, producer pins and report handling to one CLI call."""
    settings = {
        "BASELINE": BASELINE,
        "CANDIDATE": CANDIDATE,
        "POLICIES": POLICIES,
        "HELPER": HELPER,
        "BOOTSTRAP": BOOTSTRAP,
        "EXTRA_SOURCE": core.EXTRA_SOURCE + EXTRA_SOURCE,
        "__doc__": __doc__,
    }
    previous = {name: getattr(core, name) for name in settings}
    try:
        vars(core).update(settings)
        yield
    finally:
        vars(core).update(previous)




def jobs(stage):
    return [core.Job(stage/f"arm-{i}-{j}"/f"{stage.name}-{i}{j}",
                     core.ROSTER[i], policy, core.FULL_STEPS)
            for i in (1, 2) for j, policy in enumerate(POLICIES)]


def check_trace(job, metrics):
    d = metrics["diagnostics"]
    pin = "".join(f"{d[f'trace_pin_{i}']:08x}" for i in range(0, 64, 8))
    core._require(pin == core._digest(job.diagnostic.with_name("trace.npz")), "trace pin mismatch")
    core._require(d["trace_steps"] == job.steps and d["trace_action_mismatch"] == 0,
                  "action trace mismatch")
    return pin


def run_arm(job, sha, deadline):
    with configured_core():
        frozen = core.FrozenInputs.capture(True)
        core._require(sha == frozen.sha, 'source changed before launch')
        core._require(time.monotonic() < deadline, 'budget expired')
        stage = job.directory.parent
        stage.mkdir(exist_ok=False)
        args = argparse.Namespace(
            suite=core.SUITE, scenario=job.scenario, policy=job.policy, steps=job.steps,
            manifest=frozen.manifest, scenarios_dir=core.rb.DEFAULT_SCENARIOS,
            experiment_id=job.directory.name, output_root=stage, timeout_seconds=1800)
        with core._use_b02(stage, frozen):
            os.environ[core.DIAGNOSTICS_ENV] = str(job.diagnostic)
            code = core._bounded_batch(args, deadline, {})
        core._require(code == 0, f'failed B02 arm {job.directory.name}: {code}')
        frozen.verify()
        pins, metrics = core._verified_arm(job, frozen)
        check_trace(job, metrics)
        core.rb.atomic_write_json(stage / 'verified.json', pins)
        return pins



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prefix", required=True)
    args = parser.parse_args()
    start = time.monotonic()
    stage = core.rb.REPO_ROOT/"artifacts"/"nmindui-pressure"/core._prefix(args.prefix)
    core._prefix(stage.name + "-00")
    with configured_core():
        frozen = core.FrozenInputs.capture(True)
        stage.mkdir(parents=True, exist_ok=False)
        pins = {}
        with ProcessPoolExecutor(max_workers=4) as pool:
            futures = {pool.submit(run_arm, j, frozen.sha, start+2400): j for j in jobs(stage)}
            for future in as_completed(futures):
                job = futures[future]
                pins[job.directory.name] = future.result()
                print("VERIFIED", job.scenario, job.policy, flush=True)
        for job in jobs(stage):
            _, metrics = core._verified_arm(job, frozen, previous=pins[job.directory.name])
            check_trace(job, metrics)
        frozen.verify()
        core._require(time.monotonic()-start <= 2400, "trace budget exceeded")
        core.rb.atomic_write_json(stage/"verified.json", dict(pins=pins, source=frozen.sha,
                                  wall_s=time.monotonic()-start, status="VERIFIED_TRACE_ONLY"))


if __name__ == "__main__":
    main()
