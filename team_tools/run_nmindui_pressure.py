"""Run the fixed R01/R04 pressure-trim comparison through B02."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from team_tools import run_batch as rb
from team_tools.assemble_benchmark import assemble
from team_tools.benchmark import (
    BenchmarkError, _object_without_duplicate_keys, _read_summary, config_fingerprint,
    load_suite, scenario_key,
)


BASELINE = "team3_heat_balance_r01"
CANDIDATE = "team3_flow_pressure_r04"
POLICIES = (BASELINE, CANDIDATE)
SUITE = "dev_small"
ROSTER = (
    "building_train_1/fairbanks_1",
    "building_train_2/denver_8",
    "building_train_4/phoenix_8",
    "building_train_5/atlanta_6",
    "building_train_7/singapore_6",
)
SMOKE_ROSTER = ROSTER[:3]
SMOKE_STEPS, FULL_STEPS = 288, 8640
MAX_TIMEOUT, MAX_WALL = 1800, 14400
ASSETS = ("config.gin", "config.yaml", "floor_plan.npy", "zone_map.npy")
RESEARCH_DIR = "team/research/nmindui_20261209"
HELPER = "team.evaluate_nmindui"
DIAGNOSTICS_ENV = "NMINDUI_PRESSURE_DIAGNOSTICS"
BOOTSTRAP = rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    "runpy.run_module('team.evaluate_nmindui', run_name='__main__')",
)
EXTRA_SOURCE = (
    "team/evaluate_nmindui.py", "team_tools/run_nmindui_pressure.py", "uv.lock",
    "pyproject.toml", "team_tools/run_batch.py", "team_tools/benchmark.py",
    "team_tools/dataset.py", "team_tools/score_generated.py",
    "team_tools/assemble_benchmark.py",
)
NAMESPACE_INITIALIZERS = ("team/__init__.py", "team/research/__init__.py", "team_tools/__init__.py")
REWARD_FIELDS = (
    ("comfort", "productivity_weight", "total_normalized_productivity_regret", -1),
    ("cost", "energy_weight", "total_normalized_energy_cost", 1),
    ("carbon", "carbon_weight", "total_normalized_carbon_emission", 1),
)
_clock = time.monotonic


def _require(condition, reason):
    if not condition:
        raise BenchmarkError(reason)


def _number(value, name, *, minimum=None):
    _require(type(value) in (int, float) and math.isfinite(value)
             and (minimum is None or value >= minimum), f"invalid {name}: {value!r}")
    return value


def _digest(path):
    return rb.sha256_bytes(path.read_bytes())


def _json_snapshot(path):
    raw = path.read_bytes()
    value = json.loads(raw, object_pairs_hook=_object_without_duplicate_keys)
    _require(isinstance(value, dict), f"expected a JSON object in {path}")
    return value, rb.sha256_bytes(raw)


def _git(*args):
    return subprocess.check_output(
        ["git", *args], cwd=rb.REPO_ROOT, stderr=subprocess.PIPE,
    ).decode("utf-8")


def _input_key(path):
    return path.resolve().as_posix()


def _collect_sources(base_pin):
    root = rb.REPO_ROOT
    extra = set(EXTRA_SOURCE)
    extra.update(path.relative_to(root).as_posix()
                 for path in (root / RESEARCH_DIR).rglob("*.py"))
    # Namespace packages currently have no initializers here. Guard any added later.
    extra.update(name for name in NAMESPACE_INITIALIZERS if (root / name).is_file())
    return {**base_pin(), **{name: _digest(root / name) for name in sorted(extra)}}


@dataclass
class FrozenInputs:
    sha: str
    manifest: Path
    manifest_sha: str
    source_pin: dict
    input_pins: dict
    canonical_configs: dict
    pairs: list
    base_pin: object

    @classmethod
    def capture(cls, full):
        root = rb.REPO_ROOT
        manifest = rb.DEFAULT_MANIFEST.resolve()
        manifest_sha = _digest(manifest)
        data, pairs = load_suite(manifest, SUITE, root)
        _require(tuple(map(scenario_key, pairs)) == ROSTER
                 and data.get("smoke_steps") == SMOKE_STEPS
                 and data.get("full_steps") == FULL_STEPS
                 and "scenarios_dir" not in data["suites"][SUITE],
                 "benchmark manifest differs from the locked dev_small protocol")
        sha = _git("rev-parse", "HEAD").strip()
        _require(re.fullmatch("[0-9a-f]{40}", sha), "cannot freeze a Git commit")
        base_pin = rb.numeric_source_pin
        source_pin = _collect_sources(base_pin)
        if full:
            tracked = set(_git("ls-files", "-z").split("\0"))
            manifest_name = manifest.relative_to(root).as_posix()
            relevant = {*source_pin, manifest_name}
            _require(relevant <= tracked, "full benchmark requires all numerical sources to be committed")
            status = _git("status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--",
                          "smart_buildings", "team/policy", RESEARCH_DIR,
                          "team/evaluate_a.py", "score_leaderboard.py", manifest_name,
                          *EXTRA_SOURCE, *NAMESPACE_INITIALIZERS)
            changed = {entry[3:] for entry in status.split("\0") if entry}
            changed_research = {path for path in changed
                                if path.startswith(RESEARCH_DIR + "/") and path.endswith(".py")}
            _require(not changed & relevant and not changed_research,
                     "full benchmark requires a clean numerical worktree")
        input_pins = {
            scenario_key(pair): rb.scenario_input_pin(rb.DEFAULT_SCENARIOS, [pair])
            for pair in pairs
        }
        canonical = {
            key: {name: pin[_input_key(rb.DEFAULT_SCENARIOS / key / name)] for name in ASSETS}
            for key, pin in input_pins.items()
        }
        frozen = cls(sha, manifest, manifest_sha, source_pin, input_pins, canonical, pairs, base_pin)
        frozen.verify()
        return frozen

    def verified_source_pin(self):
        _require(_git("rev-parse", "HEAD").strip() == self.sha, "frozen source commit changed")
        observed = _collect_sources(self.base_pin)
        if observed != self.source_pin:
            path = next(path for path in sorted(observed.keys() | self.source_pin.keys())
                        if observed.get(path) != self.source_pin.get(path))
            raise BenchmarkError(f"frozen numerical source changed: {path}")
        _require(_digest(self.manifest) == self.manifest_sha, "frozen benchmark manifest changed")
        return self.source_pin.copy()

    def verify(self):
        self.verified_source_pin()
        input_pin = {name: digest for pin in self.input_pins.values() for name, digest in pin.items()}
        rb.verify_numeric_pin(input_pin)

    def run_config(self, job):
        return {
            "suite": SUITE, "policy": job.policy, "steps": job.steps,
            "manifest_sha256": self.manifest_sha, "scenarios": [job.scenario],
            "scenario_config_hashes": [{
                "scenario": job.scenario, "hashes": self.canonical_configs[job.scenario],
            }],
        }


@dataclass(frozen=True)
class Job:
    directory: Path
    scenario: str
    policy: str
    steps: int

    @property
    def diagnostic(self):
        return self.directory / "diagnostics.json"

    @property
    def summary(self):
        return self.directory / "results" / self.scenario / self.policy / "summary.json"


@contextmanager
def _use_b02(stage, frozen):
    originals = rb.EVALUATOR_BOOTSTRAP, rb.REGISTRY_PATH, rb.numeric_source_pin
    prior_diagnostic = os.environ.get(DIAGNOSTICS_ENV)
    try:
        rb.EVALUATOR_BOOTSTRAP = BOOTSTRAP
        rb.REGISTRY_PATH = stage / "registry.csv"
        rb.numeric_source_pin = frozen.verified_source_pin
        yield
    finally:
        rb.EVALUATOR_BOOTSTRAP, rb.REGISTRY_PATH, rb.numeric_source_pin = originals
        if prior_diagnostic is None:
            os.environ.pop(DIAGNOSTICS_ENV, None)
        else:
            os.environ[DIAGNOSTICS_ENV] = prior_diagnostic


class _EvaluatorDeadline:
    """Apply the absolute deadline where B02 calls the evaluator subprocess."""

    def __init__(self, delegate, batch_args, deadline, attempt):
        self.delegate = delegate
        self.batch_args = batch_args
        self.deadline = deadline
        self.attempt = attempt

    def __getattr__(self, name):
        return getattr(self.delegate, name)

    def run(self, command, *args, **kwargs):
        if command[:3] == [sys.executable, "-c", BOOTSTRAP]:
            remaining = self.deadline - _clock()
            if remaining <= 0:
                self.attempt["launch_blocked_by_budget"] = True
                raise BenchmarkError("wall budget exhausted before evaluator launch")
            timeout = min(self.batch_args.timeout_seconds, remaining)
            self.attempt["timeout_seconds"] = timeout
            self.batch_args.timeout_seconds = timeout
            kwargs["timeout"] = timeout
        return self.delegate.run(command, *args, **kwargs)


def _bounded_batch(batch_args, deadline, attempt):
    original = rb.subprocess
    try:
        rb.subprocess = _EvaluatorDeadline(original, batch_args, deadline, attempt)
        return rb.run_batch(batch_args)
    finally:
        rb.subprocess = original


class _ObservedGuard(BenchmarkError):
    def __init__(self, count, bindings):
        super().__init__(f"policy reported {count} guarded action steps")
        self.count = count
        self.bindings = bindings


def _diagnostics(payload, job, bindings):
    _require(type(payload.get("schema_version")) is int and payload["schema_version"] == 1
             and payload.get("helper") == HELPER, "wrong diagnostic schema or helper")
    instances = payload.get("instances")
    _require(isinstance(instances, list) and len(instances) == 1
             and isinstance(instances[0], dict), "one diagnostic policy instance required")
    instance = instances[0]
    _require(instance.get("policy") == job.policy
             and type(instance.get("action_steps")) is int and instance["action_steps"] == job.steps,
             "wrong diagnostic policy or action count")
    counters = instance.get("counters")
    _require(isinstance(counters, dict), "missing diagnostic counters")
    guarded = counters.get("occupancy_guarded_steps")
    _require(type(guarded) is int and 0 <= guarded <= job.steps, "invalid diagnostic guarded-step count")
    # A fallback may interrupt updates to the remaining counters.
    if guarded:
        raise _ObservedGuard(guarded, bindings)
    for key, value in counters.items():
        _number(value, key)
    if job.policy == CANDIDATE:
        on, eligible, trimmed = (counters.get(key) for key in ("on_plans", "eligible_plans", "trimmed_plans"))
        _require(all(type(value) is int for value in (on, eligible, trimmed))
                 and 0 <= trimmed <= eligible <= on
                 and on == counters.get("occupancy_ahu_on_steps"), "invalid pressure plan counters")
        before, after, flow_error = (
            _number(counters.get(key), key, minimum=0) for key in (
                "modeled_fan_Wh_before", "modeled_fan_Wh_after", "max_flow_relative_error",
            )
        )
        _require(after <= before and flow_error <= 2e-6, "invalid fan or airflow diagnostics")
    return counters


def _measured_totals(path, steps):
    if not path.is_file():
        return None
    fields = ("electricity_energy_cost", "natural_gas_energy_cost", "carbon_emitted")
    values = {key: [] for key in fields}
    with path.open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        _require(reader.fieldnames and set(fields) <= set(reader.fieldnames),
                 "invalid measured reward-component columns")
        for row in reader:
            for key in fields:
                values[key].append(_number(float(row[key]), key))
    _require(len(values[fields[0]]) == steps, "wrong measured reward-component row count")
    electricity, gas, carbon = (math.fsum(values[key]) for key in fields)
    return {"electricity_energy_cost": electricity, "natural_gas_energy_cost": gas,
            "total_energy_cost": math.fsum((electricity, gas)), "total_carbon_emitted": carbon}


def _reward_metrics(summary, job, measured_path):
    _require(summary.get("policy") == job.policy
             and type(summary.get("total_steps")) is int and summary["total_steps"] == job.steps,
             "wrong summary policy or horizon")
    reward = _number(summary.get("total_reward"), "total_reward")
    weights = [_number(summary.get(field), field, minimum=0) for _, field, _, _ in REWARD_FIELDS]
    denominator = math.fsum(weights)
    _require(denominator > 0, "missing positive reward weight")
    weighted = {
        name: direction * _number(summary.get(field), field) * weight / denominator
        for (name, _, field, direction), weight in zip(REWARD_FIELDS, weights)
    }
    total = math.fsum(weighted.values())
    loss = abs(reward / job.steps)
    _require(abs(total / job.steps - loss) <= 1e-8 + 1e-10 * loss,
             "weighted reward components do not reconcile to official per-step loss")
    return {
        "total_reward": reward, "loss": loss,
        **{f"weighted_{name}_loss": value / job.steps for name, value in weighted.items()},
        "weighted_loss_totals": weighted,
        "raw_component_residual": total - abs(reward),
        "measured": _measured_totals(measured_path, job.steps),
    }


def _supplemental_pins(job):
    measured = job.summary.with_name("reward_components.csv")
    return {
        "manifest_snapshot_sha256": _digest(job.directory / "manifest.yaml"),
        "measured_components_sha256": _digest(measured) if measured.is_file() else None,
    }


def _artifact_pins(job):
    return {
        "receipt_sha256": _digest(job.directory / "run.json"),
        "summary_sha256": _digest(job.summary),
        "diagnostics_sha256": _digest(job.diagnostic),
        **_supplemental_pins(job),
    }


def _verified_arm(job, frozen, previous=None):
    receipt, receipt_sha = _json_snapshot(job.directory / "run.json")
    run_config = frozen.run_config(job)
    expected_status = "SUCCEEDED_FULL" if job.steps == FULL_STEPS else "SUCCEEDED_SMOKE"
    expected = {
        "status": expected_status, "suite": SUITE, "policy": job.policy,
        "step_count": job.steps, "scenario_count_expected": 1, "workers": 1,
        "experiment_id": job.directory.name, "commit_sha": frozen.sha,
        "simulator_sha": frozen.sha, "source_guard": "before_after_sha256_v1",
        "manifest_sha256": frozen.manifest_sha, "evaluator_bootstrap": BOOTSTRAP,
        "numeric_sources_sha256": {**frozen.source_pin, **frozen.input_pins[job.scenario]},
        "run_config": run_config, "config_hash": config_fingerprint(run_config),
        "scenario_configs": run_config["scenario_config_hashes"],
    }
    for key, value in expected.items():
        _require(receipt.get(key) == value, f"run receipt has wrong {key}")
    env = receipt.get("runtime_environment", {})
    _require(isinstance(env, dict) and env.get("uv_lock_sha256") == frozen.source_pin["uv.lock"]
             and env.get("thread_limits") == rb.THREAD_LIMITS and env.get("PYTHONHASHSEED") == "0"
             and str(env.get("python")).startswith("3.12.")
             and isinstance(env.get("packages"), list)
             and {"numpy==2.0.2", "numba==0.60.0"} <= {str(p).lower() for p in env["packages"]},
             "run receipt has an invalid runtime environment")
    items = receipt.get("scenario_runs")
    _require(isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict),
             "missing or duplicate scenario in run receipt")
    item = items[0]
    _require(item.get("scenario") == job.scenario and item.get("status") == "SUCCEEDED"
             and item.get("config_hashes") == frozen.canonical_configs[job.scenario]
             and Path(item.get("summary_path", "")).resolve() == job.summary.resolve()
             and item.get("return_code") == 0, "run receipt has an invalid completed scenario")
    _require(list((job.directory / "results").rglob("summary.json")) == [job.summary],
             "expected one exact summary per arm")
    summary, summary_sha = _json_snapshot(job.summary)
    _require(item.get("summary_sha256") == summary_sha, "missing or wrong producer summary pin")
    diagnostics, diagnostic_sha = _json_snapshot(job.diagnostic)
    _require(summary.get("diagnostic_sha256") == diagnostic_sha,
             "missing or wrong producer diagnostic pin")
    bindings = {
        "receipt_sha256": receipt_sha, "summary_sha256": summary_sha,
        "diagnostics_sha256": diagnostic_sha, **_supplemental_pins(job),
    }
    _require(bindings["manifest_snapshot_sha256"] == frozen.manifest_sha,
             "run manifest snapshot differs from the frozen manifest")
    _require(previous is None or bindings == previous, f"verified artifacts changed: {job.directory.name}")
    counters = _diagnostics(diagnostics, job, bindings)
    metrics = _reward_metrics(summary, job, job.summary.with_name("reward_components.csv"))
    metrics.update({
        "experiment_id": job.directory.name,
        "runtime_wall_s": _number(item.get("runtime_wall_s"), "runtime_wall_s", minimum=0),
        "process_cpu_s": _number(item.get("process_cpu_s"), "process_cpu_s", minimum=0),
        "diagnostics": counters,
        "modeled_fan_Wh_saved": (
            counters["modeled_fan_Wh_before"] - counters["modeled_fan_Wh_after"]
            if job.policy == CANDIDATE else None
        ),
    })
    return bindings, metrics


def _limited_int(maximum):
    def parse(value):
        try:
            parsed = int(value)
        except ValueError:
            raise argparse.ArgumentTypeError("must be an integer") from None
        if not 1 <= parsed <= maximum:
            raise argparse.ArgumentTypeError(f"must be from 1 to {maximum}")
        return parsed
    return parse


def _prefix(value):
    _require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,47}", value)
             and not value.endswith(".")
             and not re.fullmatch(r"(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])",
                                  value.split(".")[0], re.IGNORECASE),
             "experiment prefix must be a safe 1–48 character filename")
    return value


def _pair_rows(complete, selected):
    rows = []
    for scenario in selected:
        if (scenario, BASELINE) not in complete or (scenario, CANDIDATE) not in complete:
            continue
        baseline = complete[scenario, BASELINE]
        candidate = complete[scenario, CANDIDATE]
        rows.append({
            "scenario": scenario, "baseline": baseline, "candidate": candidate,
            "delta_loss": candidate["loss"] - baseline["loss"],
            "delta_weighted_comfort_loss": candidate["weighted_comfort_loss"] - baseline["weighted_comfort_loss"],
            "delta_weighted_cost_loss": candidate["weighted_cost_loss"] - baseline["weighted_cost_loss"],
            "delta_weighted_carbon_loss": candidate["weighted_carbon_loss"] - baseline["weighted_carbon_loss"],
        })
    return rows


def _report(driver, complete, selected, assembled):
    rows = _pair_rows(complete, selected)
    activated = any(metrics["diagnostics"].get("trimmed_plans", 0) > 0
                    for metrics in complete.values())
    report = {
        "status": "INCONCLUSIVE", "driver_status": driver["status"], "failure": driver["failure"],
        "steps": driver["steps"], "source_sha": driver["source_sha"], "rows": rows,
        "activation_observed": activated, "mean_loss": None,
        "relative_mean_loss_reduction": None, "gates": None,
        "contract_reset_precondition": driver["contract_reset_precondition"],
    }
    if driver["status"] == "FAILED_GUARD":
        report.update(status="KEEP_R01", observed_guard=driver["observed_guard"])
    if driver["status"] == "SUCCEEDED_SMOKE" and selected == SMOKE_ROSTER and not activated:
        report["status"] = "INSUFFICIENT_OPPORTUNITY"
    if assembled is None:
        return report
    means = {policy: assembled["policies"][policy]["mean_loss"] for policy in POLICIES}
    gain = (means[BASELINE] - means[CANDIDATE]) / means[BASELINE] if means[BASELINE] > 0 else None
    gates = {
        "relative_mean_loss_reduction": gain is not None and gain >= 0.001,
        "per_case_total_loss_regression": all(row["delta_loss"] <= 1e-7 for row in rows),
        "per_case_comfort_regression": all(row["delta_weighted_comfort_loss"] <= 1e-6 for row in rows),
        "activation": activated,
        "source_and_input_provenance": True,
    }
    report.update(
        status="ELIGIBLE_FOR_REVIEW" if all(gates.values()) else "KEEP_R01",
        mean_loss=means, relative_mean_loss_reduction=gain, gates=gates,
    )
    return report


def _run(args):
    started = _clock()
    deadline = started + args.max_wall_seconds
    full = args.steps == FULL_STEPS
    prefix = _prefix(args.experiment_prefix)
    selected = (args.scenario,) if args.scenario else (ROSTER if full else SMOKE_ROSTER)
    _require(all(key in ROSTER for key in selected), "scenario is outside the locked dev_small roster")
    stage = rb.REPO_ROOT / "artifacts" / "nmindui-pressure" / prefix
    _require(not stage.exists(), f"experiment output already exists: {stage}")
    frozen = FrozenInputs.capture(full)
    stage.mkdir(parents=True, exist_ok=False)
    jobs = [
        Job(stage / f"{prefix}-{number:03}", scenario, policy, args.steps)
        for number, (scenario, policy) in enumerate(
            ((key, policy) for key in selected for policy in POLICIES), start=1,
        )
    ]
    driver = {
        "experiment_prefix": prefix, "suite": SUITE, "steps": args.steps,
        "source_sha": frozen.sha, "manifest_sha256": frozen.manifest_sha,
        "numeric_sources_sha256": frozen.source_pin, "scenario_inputs_sha256": frozen.input_pins,
        "scenario_config_hashes": frozen.canonical_configs,
        "evaluator_bootstrap": BOOTSTRAP, "diagnostic_helper": HELPER,
        "contract_reset_precondition": {
            "source_sha": frozen.sha, "status": "REQUIRES_SOURCE_BOUND_REVIEW",
            "tests": "tests/test_nmindui_pressure_trim.py",
        },
        "workers": 1, "retries": 0, "timeout_seconds": args.timeout_seconds,
        "max_wall_seconds": args.max_wall_seconds, "status": "RUNNING", "failure": None,
        "jobs_expected": [{"id": job.directory.name, "scenario": job.scenario, "policy": job.policy}
                          for job in jobs],
    }
    attempts, validated, complete = [], {}, {}
    assembled = None

    def save():
        driver["runtime_wall_s"] = _clock() - started
        rb.atomic_write_json(stage / "driver.json", driver)
        rb.atomic_write_json(stage / "index.json", {
            "run_dirs": [str(job.directory) for job in validated],
            "attempts": attempts,
        })
        rb.atomic_write_json(stage / "assembled.json", assembled if assembled is not None else {
            "status": "INCONCLUSIVE", "driver_status": driver["status"], "mean_loss": None,
        })
        rb.atomic_write_json(stage / "report.json", _report(driver, complete, selected, assembled))

    active = None
    save()
    try:
        with _use_b02(stage, frozen):
            for job in jobs:
                frozen.verify()
                if _clock() >= deadline:
                    driver.update(status="INCOMPLETE_BUDGET", failure="wall budget exhausted")
                    break
                active = {
                    "id": job.directory.name, "scenario": job.scenario, "policy": job.policy,
                    "steps": job.steps, "status": "RUNNING", "timeout_seconds": None,
                    "directory": str(job.directory),
                }
                attempts.append(active)
                os.environ[DIAGNOSTICS_ENV] = str(job.diagnostic)
                batch_args = argparse.Namespace(
                    suite=SUITE, scenario=job.scenario, policy=job.policy, steps=job.steps,
                    manifest=frozen.manifest, scenarios_dir=rb.DEFAULT_SCENARIOS,
                    experiment_id=job.directory.name, output_root=stage, timeout_seconds=args.timeout_seconds,
                )
                exit_code = _bounded_batch(batch_args, deadline, active)
                active["exit_code"] = exit_code
                frozen.verify()
                if exit_code:
                    failure = _read_summary(job.directory / "run.json")
                    status = "INCOMPLETE_BUDGET" if active.get("launch_blocked_by_budget") else (
                        failure.get("status", "FAILED")
                    )
                    active.update(status=status, receipt_sha256=_digest(job.directory / "run.json"))
                    driver.update(status=status, failure=failure.get("failure", "B02 arm failed"))
                    break
                try:
                    bindings, metrics = _verified_arm(job, frozen)
                except _ObservedGuard as guard:
                    evidence = {
                        "experiment_id": job.directory.name, "scenario": job.scenario,
                        "policy": job.policy, "guarded_steps": guard.count,
                        **guard.bindings,
                    }
                    active.update(status="FAILED_GUARD", guarded_steps=guard.count, **guard.bindings)
                    driver.update(status="FAILED_GUARD", failure=str(guard), observed_guard=evidence)
                    break
                active.update(status="VERIFIED", **bindings)
                validated[job] = bindings
                complete[job.scenario, job.policy] = metrics
                active = None
                save()
            else:
                driver["status"] = "SUCCEEDED_FULL" if full and selected == ROSTER else (
                    "SUCCEEDED_FULL_PAIR" if full else "SUCCEEDED_SMOKE"
                )

        frozen.verify()
        if driver["status"] == "SUCCEEDED_FULL":
            _require(len(validated) == len(jobs) == 10, "full benchmark requires exactly ten verified arms")
            for job, prior in validated.items():
                _verified_arm(job, frozen, previous=prior)
            assembled = assemble(
                [job.directory for job in jobs], frozen.pairs, POLICIES,
                frozen.manifest_sha, frozen.sha, SUITE, frozen.canonical_configs,
            )
            frozen.verify()
            for job, prior in validated.items():
                _require(_artifact_pins(job) == prior,
                         f"verified artifacts changed during assembly: {job.directory.name}")
        if driver["status"].startswith("SUCCEEDED") and _clock() >= deadline:
            assembled = None
            driver.update(status="INCOMPLETE_BUDGET", failure="wall budget exhausted")
    except (OSError, ValueError, TypeError, KeyError, OverflowError, subprocess.SubprocessError) as error:
        assembled = None
        driver.update(status="FAILED_VALIDATION", failure=str(error))
        if active is not None:
            active.update(status="FAILED_VALIDATION", failure=str(error))
    except KeyboardInterrupt:
        assembled = None
        driver.update(status="INTERRUPTED", failure="benchmark interrupted")
        if active is not None:
            active["status"] = "INTERRUPTED"
    finally:
        save()

    print(f"{driver['status']} | {stage / 'report.json'}")
    return 0 if driver["status"].startswith("SUCCEEDED") else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, choices=(SMOKE_STEPS, FULL_STEPS), default=SMOKE_STEPS)
    parser.add_argument("--scenario", help="Run one declared BUILDING/WEATHER pair")
    parser.add_argument("--experiment-prefix", required=True)
    parser.add_argument("--timeout-seconds", type=_limited_int(MAX_TIMEOUT), default=MAX_TIMEOUT)
    parser.add_argument("--max-wall-seconds", type=_limited_int(MAX_WALL), default=MAX_WALL)
    try:
        return _run(parser.parse_args(argv))
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"INVALID EXPERIMENT: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
