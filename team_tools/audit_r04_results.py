"""Audit the frozen Kaggle CPU R04 export without running an evaluator."""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import tempfile
import tomllib
import zipfile
import zlib

from team_tools import run_nmindui_pressure as runner
from team_tools.assemble_benchmark import PROTECTED, assemble
from team_tools.benchmark import (
    BenchmarkError,
    _object_without_duplicate_keys,
    config_fingerprint,
    load_suite,
    scenario_key,
)
from team_tools.build_kaggle_r04_cpu import ORIGINAL_POLICY, ORIGINAL_POLICY_SHA256


SOURCE_SHA = "6cd9e21959cf7f833c32b432104d6a9dd71c4fb1"
SOURCE_ZIP_SHA256 = "7b62f01dcc0bd21a638db351bdc7fcdef49c180793bb19537ab485358205242c"
# Bytes emitted by export_results for the reviewed v2 notebook's SOURCE_MANIFEST.
SOURCE_MANIFEST_SHA256 = "81db8396c7884c2caaf3a74ce22aba4a990dd3913d5aac4efe757db1b17572cc"
KAGGLE_WORKSPACE = ".r04-work"
SNAPSHOT_BRANCH = "kaggle-r04-snapshot"
SUMMARY_MEMBER = "r04-summary.json"
AUDIT_SCHEMA = "r04-results-audit-v1"
MANIFEST = "configs/benchmark_manifest.yaml"
SCENARIOS = "smart_buildings/training_scenarios"
SHARED_MODULES = (
    "team_tools/assemble_benchmark.py",
    "team_tools/benchmark.py",
    "team_tools/run_batch.py",
    "team_tools/run_nmindui_pressure.py",
    "team_tools/score_generated.py",
)
MAX_COPY_BYTES = 64 * 1024 * 1024
MAX_JSON_BYTES = 8 * 1024 * 1024
METER_FIELDS = ("electricity_energy_cost", "natural_gas_energy_cost",
                "total_energy_cost", "total_carbon_emitted")
ARM_METRICS = ("loss", "weighted_comfort_loss", "weighted_cost_loss", "weighted_carbon_loss")
METADATA_FILES = {"run.json", "summary.json", "diagnostics.json", "reward_components.csv"}


class GuardRejected(BenchmarkError):
    """An independently bound guard event precludes acceptance of R04."""

    def __init__(self, evidence, verified_arms):
        self.evidence = evidence
        self.verified_arms = verified_arms
        super().__init__(
            f"{evidence['experiment_id']} ({evidence['scenario']}, {evidence['policy']}): "
            f"{evidence['guarded_steps']} producer-bound guarded action steps"
        )


def require_equal(actual, expected, label):
    if (type(actual) is bool) != (type(expected) is bool) or actual != expected:
        raise BenchmarkError(f"{label} mismatch")


def require_fields(record, expected, label):
    for key, value in expected.items():
        require_equal(record.get(key), value, f"{label}: {key}")


def path_parts(name):
    parts = name.split("/")
    for part in parts:
        if (part in ("", ".", "..") or part.casefold() == ".git"
                or part.endswith((".", " ")) or any(ord(char) < 32 for char in part)
                or re.search(r'[:\\<>|*?"]', part)
                or re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9¹²³]|lpt[0-9¹²³])(?:\..*)?", part)):
            raise BenchmarkError(f"unsafe ZIP path: {name!r}")
    return parts


def archive_members(archive):
    """Check the entire central directory before reading or staging any member."""
    files, seen, layout = {}, set(), {}
    for entry in archive.infolist():
        name = entry.filename.removesuffix("/")
        parts = path_parts(name)
        kind = stat.S_IFMT(entry.external_attr >> 16)
        expected_kind = stat.S_IFDIR if entry.is_dir() else stat.S_IFREG
        if (entry.filename != entry.orig_filename or name.casefold() in seen
                or kind not in (0, expected_kind) or entry.flag_bits & 1
                or (entry.create_system == 0 and entry.external_attr & 0x400)):
            raise BenchmarkError(f"duplicate, linked or unsupported ZIP entry: {name!r}")
        seen.add(name.casefold())
        for length in range(1, len(parts) + 1):
            prefix = "/".join(parts[:length])
            item = (prefix, length < len(parts) or entry.is_dir())
            require_equal(layout.setdefault(prefix.casefold(), item), item, "ZIP path layout")
        if not entry.is_dir():
            files[name] = entry
    return files


def read_member(archive, members, name, limit=MAX_JSON_BYTES):
    if name not in members:
        raise BenchmarkError(f"missing archive member: {name}")
    if members[name].file_size > limit:
        raise BenchmarkError(f"archive member exceeds audit size limit: {name}")
    return archive.read(members[name])


def copy_member(archive, members, name, root, relative):
    if name not in members:
        raise BenchmarkError(f"missing archive member: {name}")
    if members[name].file_size > MAX_COPY_BYTES:
        raise BenchmarkError(f"archive member exceeds staging size limit: {name}")
    target = root.joinpath(*path_parts(relative))
    target.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(members[name]) as source, target.open("xb") as destination:
        shutil.copyfileobj(source, destination)
    return target


def decode_json(raw, label):
    def reject_constant(value):
        raise BenchmarkError(f"{label}: nonfinite JSON value {value}")

    def finite_float(value):
        result = float(value)
        runner._number(result, f"{label}: JSON number")
        return result

    value = json.loads(raw, object_pairs_hook=_object_without_duplicate_keys,
                       parse_constant=reject_constant, parse_float=finite_float)
    if not isinstance(value, dict):
        raise BenchmarkError(f"{label}: expected JSON object")
    return value


def load_source(archive, members, staging, remote_source):
    """Derive source and input hash maps from the pinned original payload."""
    repo = Path(__file__).resolve().parents[1]
    for name in SHARED_MODULES:
        # Windows checkout may use CRLF for these Python modules.
        require_equal((repo / name).read_bytes().replace(b"\r\n", b"\n"),
                      read_member(archive, members, name), f"local auditor dependency {name}")

    for name in (MANIFEST, "smart_buildings/training_set.yaml"):
        copy_member(archive, members, name, staging, name)
    manifest, pairs = load_suite(staging / MANIFEST, runner.SUITE, staging)
    require_equal(tuple(map(scenario_key, pairs)), runner.ROSTER, "source roster")
    require_fields(manifest, {"smoke_steps": runner.SMOKE_STEPS, "full_steps": runner.FULL_STEPS},
                   "source benchmark manifest")
    if "scenarios_dir" in manifest["suites"][runner.SUITE]:
        raise BenchmarkError("unexpected source scenario path override")

    research_files = {name for name in members if name.startswith(runner.RESEARCH_DIR + "/")
                      and name.endswith(".py")}
    source_files = {
        *runner.EXTRA_SOURCE, *research_files, *(set(runner.NAMESPACE_INITIALIZERS) & members.keys()),
        *(name for name in members if name.startswith(PROTECTED)),
    }
    source_pins = {}
    for name in sorted(source_files):
        with archive.open(members[name]) as stream:
            source_pins[name] = hashlib.file_digest(stream, "sha256").hexdigest()
    policy_pins = {name: source_pins[name] for name in sorted(research_files)}
    require_equal(policy_pins[ORIGINAL_POLICY], ORIGINAL_POLICY_SHA256, "inherited policy SHA-256")
    source_inputs, configs = {}, {}
    for scenario in runner.ROSTER:
        directory = f"{SCENARIOS}/{scenario}"
        configs[scenario] = {name: source_pins[f"{directory}/{name}"] for name in runner.ASSETS}
        paths = {f"{directory}/{name}" for name in runner.ASSETS}
        gin = read_member(archive, members, f"{directory}/config.gin").decode("utf-8")
        for macro in ("weather_csv_path", "floor_plan_filepath", "zone_map_filepath"):
            match = re.search(rf"(?m)^\s*{macro}\s*=\s*(['\"].*['\"])\s*(?:#.*)?$", gin)
            if match is None:
                raise BenchmarkError(f"missing source input macro: {scenario} {macro}")
            relative = ast.literal_eval(match[1])
            path_parts(relative)
            paths.add(relative)
        source_inputs[scenario] = {f"{remote_source}/{name}": source_pins[name]
                                   for name in sorted(paths)}
    dependencies = tomllib.loads(read_member(archive, members, "pyproject.toml").decode("utf-8"))
    return {
        "source_pins": source_pins, "input_pins": source_inputs, "configs": configs,
        "pairs": pairs, "policy_pins": policy_pins, "dependencies": dependencies["project"]["dependencies"],
        "manifest_sha": runner._digest(staging / MANIFEST),
    }


def check_runtime(runtime, dependencies, driver):
    require_fields(runtime, {
        "workers": 1, "threads": 1, "retries": 0, "timeout_seconds": runner.MAX_TIMEOUT,
        "max_wall_seconds": runner.MAX_WALL, "accelerator": "cpu", "numpy": "2.0.2",
        "numba": "0.60.0", "declared_pins": dependencies, "driver_wall_s": driver["runtime_wall_s"],
    }, "Kaggle runtime")
    if not re.fullmatch(r"3\.12\.\d+", runtime.get("python", "")) or not runtime.get("platform"):
        raise BenchmarkError("invalid recorded Kaggle Python or platform")
    elapsed = runner._number(runtime.get("elapsed_wall_s_including_setup"), "notebook wall seconds", minimum=0)
    driver_elapsed = runner._number(driver["runtime_wall_s"], "driver wall seconds", minimum=0)
    if elapsed < driver_elapsed or (driver["status"] == "SUCCEEDED_FULL" and driver_elapsed >= runner.MAX_WALL):
        raise BenchmarkError("recorded wall times violate the experiment budget")


def check_environment(env, runtime, lock, prefix):
    if not isinstance(env, dict):
        raise BenchmarkError("missing B02 runtime environment")
    require_fields(env, {
        "platform": runtime["platform"], "uv_lock_sha256": lock,
        "thread_limits": runner.rb.THREAD_LIMITS, "PYTHONHASHSEED": "0",
        "executable": f"/kaggle/working/{KAGGLE_WORKSPACE}/{prefix}/venv/bin/python",
    }, "B02 runtime")
    require_equal(env.get("python", "").partition(" ")[0], runtime["python"], "B02 Python version")
    packages = env.get("packages")
    if not isinstance(packages, list) or any(not isinstance(pin, str) for pin in packages):
        raise BenchmarkError("invalid B02 package inventory")

    def distribution(pin):
        name, separator, version = pin.partition("==")
        if not (name and separator and version):
            raise BenchmarkError("unversioned distribution in runtime package inventory")
        return re.sub(r"[-_.]+", "-", name.lower()), version

    installed = dict(map(distribution, packages))
    require_equal(len(installed), len(packages), "unique B02 runtime packages")
    for name, version in map(distribution, runtime["declared_pins"]):
        require_equal(installed.get(name), version, f"declared runtime dependency {name}")


def verify_arm(job, attempt, frozen, snapshot, remote_source, remote_job, prefix, runtime):
    label = job.directory.name
    bindings = runner._artifact_pins(job)
    require_fields(attempt, bindings, f"{label} archival index SHA-256")
    receipt = decode_json((job.directory / "run.json").read_bytes(), label)
    config_hashes = frozen["configs"][job.scenario]
    run_config = {
        "suite": runner.SUITE, "policy": job.policy, "steps": job.steps,
        "manifest_sha256": frozen["manifest_sha"], "scenarios": [job.scenario],
        "scenario_config_hashes": [{"scenario": job.scenario, "hashes": config_hashes}],
    }
    require_fields(receipt, {
        "status": "SUCCEEDED_FULL", "suite": runner.SUITE, "policy": job.policy,
        "step_count": job.steps, "scenario_count_expected": 1, "workers": 1,
        "experiment_id": label, "branch": SNAPSHOT_BRANCH, "commit_sha": snapshot,
        "simulator_sha": snapshot, "source_guard": "before_after_sha256_v1",
        "evaluator_bootstrap": runner.BOOTSTRAP, "manifest_sha256": frozen["manifest_sha"],
        "numeric_sources_sha256": {**frozen["source_pins"], **frozen["input_pins"][job.scenario]},
        "run_config": run_config, "config_hash": config_fingerprint(run_config),
        "scenario_configs": run_config["scenario_config_hashes"], "working_tree_dirty": False,
        "working_tree_sha256": runner.rb.sha256_bytes(b"[]"),
        "manifest_path": f"{remote_source}/{MANIFEST}", "results_dir": f"{remote_job}/results",
    }, label)
    require_equal(bindings["manifest_snapshot_sha256"], frozen["manifest_sha"], f"{label} manifest bytes")
    require_equal((job.directory / "tracked_changes.patch").read_bytes(), b"", f"{label} source patch")
    with zipfile.ZipFile(job.directory / "changed_files.zip") as changes:
        require_equal(changes.infolist(), [], f"{label} changed source ZIP")
    check_environment(receipt.get("runtime_environment"), runtime, frozen["source_pins"]["uv.lock"], prefix)

    items = receipt.get("scenario_runs")
    if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
        raise BenchmarkError(f"{label}: exactly one successful scenario receipt required")
    item = items[0]
    # Treat producer paths as exact strings. Construct local paths from Job
    # and the validated archive layout, independently of the receipt strings.
    require_fields(item, {
        "scenario": job.scenario, "status": "SUCCEEDED", "config_hashes": config_hashes,
        "return_code": 0, "summary_sha256": bindings["summary_sha256"],
        "summary_path": f"{remote_job}/results/{job.scenario}/{job.policy}/summary.json",
    }, f"{label} producer scenario")
    summary = decode_json(job.summary.read_bytes(), f"{label} evaluator summary")
    require_equal(summary.get("diagnostic_sha256"), bindings["diagnostics_sha256"],
                  f"{label} producer-diagnostic SHA-256")
    diagnostic = decode_json(job.diagnostic.read_bytes(), f"{label} diagnostics")
    counters = runner._diagnostics(diagnostic, job, bindings)
    measured = job.summary.with_name("reward_components.csv")
    with measured.open(newline="", encoding="utf-8") as stream:
        header = next(csv.reader(stream), [])
    if len(header) != len(set(header)):
        raise BenchmarkError(f"{label}: duplicate measured reward-component columns")
    metrics = runner._reward_metrics(summary, job, measured)
    metrics.update({
        "experiment_id": label,
        "runtime_wall_s": runner._number(item.get("runtime_wall_s"), "scenario wall seconds", minimum=0),
        "process_cpu_s": runner._number(item.get("process_cpu_s"), "scenario CPU seconds", minimum=0),
        "diagnostics": counters,
        "modeled_fan_Wh_saved": (counters["modeled_fan_Wh_before"] - counters["modeled_fan_Wh_after"]
                                 if job.policy == runner.CANDIDATE else None),
    })
    return metrics, receipt["runtime_environment"]


def check_summary(summary, report, attempts, verified_arms):
    failed_guard = report["driver_status"] == "FAILED_GUARD"
    require_fields(summary, {
        "status": "FAILED_GUARD" if failed_guard else "VERIFIED_FULL",
        "failure": report["failure"], "driver_status": report["driver_status"],
        "mode": "full", "suite": runner.SUITE, "steps": runner.FULL_STEPS,
        "verified_arms": verified_arms,
        "attempts": [{key: item[key] for key in ("id", "scenario", "policy", "status", "timeout_seconds")}
                     for item in attempts],
        "cases": report["rows"], "mean_loss": report["mean_loss"],
        "relative_mean_loss_reduction": report["relative_mean_loss_reduction"],
        "gates": report["gates"], "recommendation": None if failed_guard else report["status"],
        "activation_observed": report["activation_observed"],
        "contract_reset_precondition": report["contract_reset_precondition"],
    }, "downloaded notebook summary")


def verify_results(results, source, external_summary, temporary):
    members = archive_members(results)
    source_members = archive_members(source)

    def metadata(name):
        return decode_json(read_member(results, members, name), name)

    summary_bytes = read_member(results, members, SUMMARY_MEMBER)
    require_equal(external_summary, summary_bytes, "downloaded and archived summary bytes")
    summary = decode_json(summary_bytes, SUMMARY_MEMBER)
    packaging_bytes = read_member(results, members, "source-manifest.json")
    require_equal(runner.rb.sha256_bytes(packaging_bytes), SOURCE_MANIFEST_SHA256, "v2 source manifest bytes")
    packaging = decode_json(packaging_bytes, "source-manifest.json")
    require_equal(summary.get("source"), packaging, "summary source manifest")
    require_fields(packaging, {"source_sha": SOURCE_SHA, "source_zip_sha256": SOURCE_ZIP_SHA256},
                   "v2 source manifest")
    snapshot = summary.get("snapshot_sha")
    if not isinstance(snapshot, str) or not re.fullmatch(r"[0-9a-f]{40}", snapshot) or snapshot == SOURCE_SHA:
        raise BenchmarkError("missing distinct Kaggle snapshot SHA")
    prefix = summary.get("experiment_prefix")
    if not isinstance(prefix, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", prefix):
        raise BenchmarkError("invalid Kaggle experiment prefix")
    remote_source = f"/kaggle/working/{KAGGLE_WORKSPACE}/{prefix}/source"
    remote_stage = f"{remote_source}/artifacts/nmindui-pressure/{prefix}"
    frozen = load_source(source, source_members, temporary / "source-data", remote_source)
    require_equal(packaging.get("policy_source_sha256"), frozen["policy_pins"],
                  "v2 policy source SHA-256 map")

    jobs = [
        runner.Job(temporary / "arms" / f"{prefix}-{number:03}", scenario, policy, runner.FULL_STEPS)
        for number, (scenario, policy) in enumerate(
            ((scenario, policy) for scenario in runner.ROSTER for policy in runner.POLICIES), 1
        )
    ]
    job_records = [{"id": job.directory.name, "scenario": job.scenario, "policy": job.policy} for job in jobs]
    remote_jobs = [f"{remote_stage}/{job.directory.name}" for job in jobs]
    required_job_members = []
    for job in jobs:
        summary_dir = f"results/{job.scenario}/{job.policy}"
        required_job_members.append({
            "run.json", "diagnostics.json", "manifest.yaml", "tracked_changes.patch", "changed_files.zip",
            f"{summary_dir}/summary.json", f"{summary_dir}/reward_components.csv",
        })
    by_job = {job.directory.name: names for job, names in zip(jobs, required_job_members)}
    driver = metadata("raw/driver.json")
    failed_guard = driver.get("status") == "FAILED_GUARD"
    if not failed_guard:
        require_fields(driver, {"status": "SUCCEEDED_FULL", "failure": None}, "archived driver")
    reset_precondition = {
        "source_sha": snapshot, "status": "REQUIRES_SOURCE_BOUND_REVIEW",
        "tests": "tests/test_nmindui_pressure_trim.py",
    }
    require_fields(driver, {
        "experiment_prefix": prefix, "suite": runner.SUITE,
        "steps": runner.FULL_STEPS, "source_sha": snapshot,
        "manifest_sha256": frozen["manifest_sha"], "numeric_sources_sha256": frozen["source_pins"],
        "scenario_inputs_sha256": frozen["input_pins"], "scenario_config_hashes": frozen["configs"],
        "evaluator_bootstrap": runner.BOOTSTRAP, "diagnostic_helper": runner.HELPER,
        "contract_reset_precondition": reset_precondition, "jobs_expected": job_records,
        "workers": 1, "retries": 0, "timeout_seconds": runner.MAX_TIMEOUT,
        "max_wall_seconds": runner.MAX_WALL,
    }, "archived driver")

    runtime = summary.get("runtime")
    if not isinstance(runtime, dict):
        raise BenchmarkError("missing recorded Kaggle runtime")
    check_runtime(runtime, frozen["dependencies"], driver)

    index = metadata("raw/index.json")
    attempts = index.get("attempts")
    if not isinstance(attempts, list) or not 1 <= len(attempts) <= len(jobs):
        raise BenchmarkError("invalid number of archived arm attempts")
    if not failed_guard and len(attempts) != len(jobs):
        raise BenchmarkError("full evidence requires exactly ten attempts")
    completed_count = len(attempts) - int(failed_guard)
    require_equal(index.get("run_dirs"), remote_jobs[:completed_count], "index run directory order and identity")
    attempted_ids = {job.directory.name for job in jobs[:len(attempts)]}
    for name in members:
        parts = name.split("/")
        if parts[0] == "raw" and len(parts) >= 3:
            if parts[1] not in attempted_ids:
                raise BenchmarkError(f"unexpected raw arm: {parts[1]}")
            if parts[-1] in METADATA_FILES and "/".join(parts[2:]) not in by_job[parts[1]]:
                raise BenchmarkError(f"unexpected arm evidence location: {name}")

    complete = {}
    shared_environment = None
    for job, record, remote_job, attempt in zip(jobs, job_records, remote_jobs, attempts):
        guard_attempt = failed_guard and len(complete) == completed_count
        if not isinstance(attempt, dict):
            raise BenchmarkError("invalid attempt record")
        require_fields(attempt, {
            **record, "steps": runner.FULL_STEPS, "exit_code": 0, "directory": remote_job,
            "status": "FAILED_GUARD" if guard_attempt else "VERIFIED",
        }, "archived index attempt")
        timeout = runner._number(attempt.get("timeout_seconds"), "attempt timeout", minimum=0)
        if not 0 < timeout <= runner.MAX_TIMEOUT:
            raise BenchmarkError("attempt timeout violates the experiment budget")
        for name in sorted(by_job[job.directory.name]):
            copy_member(results, members, f"raw/{job.directory.name}/{name}", job.directory, name)
        try:
            metrics, environment = verify_arm(
                job, attempt, frozen, snapshot, remote_source, remote_job, prefix, runtime,
            )
        except runner._ObservedGuard as guard:
            guard_evidence = {
                "experiment_id": job.directory.name, "scenario": job.scenario,
                "policy": job.policy, "guarded_steps": guard.count, **guard.bindings,
            }
            if guard_attempt:
                require_equal(attempt.get("guarded_steps"), guard.count, "index guard count")
                require_equal(driver.get("observed_guard"), guard_evidence, "driver guard evidence")
                require_equal(driver.get("failure"), str(guard), "driver guard failure")
                report = runner._report(driver, complete, runner.ROSTER, None)
                require_equal(metadata("raw/report.json"), report, "recomputed guard report")
                require_equal(metadata("raw/assembled.json"), {
                    "status": "INCONCLUSIVE", "driver_status": "FAILED_GUARD", "mean_loss": None,
                }, "guard-blocked assembly")
                check_summary(summary, report, attempts, len(complete))
            raise GuardRejected({**guard_evidence, "snapshot_sha": snapshot}, len(complete)) from guard
        if guard_attempt:
            raise BenchmarkError("archived guard failure has no producer-bound guarded action steps")
        if shared_environment is None:
            shared_environment = environment
        require_equal(environment, shared_environment, "shared runtime across all arms")
        complete[job.scenario, job.policy] = metrics

    assembly = assemble([job.directory for job in jobs], frozen["pairs"], runner.POLICIES,
                        frozen["manifest_sha"], snapshot, runner.SUITE, frozen["configs"])
    require_equal(metadata("raw/assembled.json"), assembly, "recomputed strict assembly")
    report = runner._report(driver, complete, runner.ROSTER, assembly)
    require_equal(metadata("raw/report.json"), report, "recomputed paired report")
    check_summary(summary, report, attempts, len(jobs))
    cases = []
    for case in report["rows"]:
        measured_delta = {
            key: runner._number(case["candidate"]["measured"][key]
                                - case["baseline"]["measured"][key], f"measured {key} delta")
            for key in METER_FIELDS
        }
        cases.append({**case, "delta_measured": measured_delta})
    means = report["mean_loss"]
    return {
        "status": "VERIFIED", "decision": report["status"], "verified_arms": len(jobs),
        "cases": cases, "gates": report["gates"],
        "mean": {"loss": means, "delta_loss": means[runner.CANDIDATE] - means[runner.BASELINE],
                 "relative_mean_loss_reduction": report["relative_mean_loss_reduction"]},
        "provenance": {
            "experiment_prefix": prefix, "source_sha": SOURCE_SHA, "snapshot_sha": snapshot,
            "source_zip_sha256": SOURCE_ZIP_SHA256, "source_manifest_sha256": SOURCE_MANIFEST_SHA256,
            "benchmark_manifest_sha256": frozen["manifest_sha"], "policy_source_sha256": frozen["policy_pins"],
            "runtime": runtime, "numeric_source_files_verified": len(frozen["source_pins"]),
            "input_files_verified_by_case": {key: len(paths) for key, paths in frozen["input_pins"].items()},
            "arm_artifact_sha256": {item["id"]: {key: value for key, value in item.items()
                                                if key.endswith("_sha256")} for item in attempts},
            "strict_assembly": assembly["status"],
        },
    }


def write_cases(path, cases):
    columns = [
        "scenario",
        *(f"{arm}_{key}" for key in (*ARM_METRICS, *METER_FIELDS, "runtime_wall_s", "process_cpu_s",
                                    "occupancy_guarded_steps", "trimmed_plans", "modeled_fan_Wh_saved")
          for arm in ("baseline", "candidate")),
        *(f"delta_{key}" for key in (*ARM_METRICS, *METER_FIELDS)),
    ]
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for case in cases:
            row = {"scenario": case["scenario"], **{f"delta_{key}": case[f"delta_{key}"] for key in ARM_METRICS}}
            for arm in ("baseline", "candidate"):
                metrics = case[arm]
                values = {**metrics["measured"], **{key: metrics[key] for key in (
                    *ARM_METRICS, "runtime_wall_s", "process_cpu_s", "modeled_fan_Wh_saved",
                )}, "occupancy_guarded_steps": metrics["diagnostics"]["occupancy_guarded_steps"],
                    "trimmed_plans": metrics["diagnostics"].get("trimmed_plans")}
                row.update({f"{arm}_{key}": value for key, value in values.items()})
            for key in METER_FIELDS:
                row[f"delta_{key}"] = case["delta_measured"][key]
            writer.writerow(row)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("--results-zip", "--summary", "--source-zip", "--output"):
        parser.add_argument(flag, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        args.output.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        parser.error(f"output must be a fresh directory: {error}")

    audit = {
        "schema": AUDIT_SCHEMA, "status": "INCONCLUSIVE", "decision": "INCONCLUSIVE",
        "gates": None, "mean": None, "cases": [], "errors": [], "verified_arms": 0,
        "provenance": {"expected_source_zip_sha256": SOURCE_ZIP_SHA256},
    }
    try:
        with (args.summary.open("rb") as summary, args.source_zip.open("rb") as source,
              args.results_zip.open("rb") as results, tempfile.TemporaryDirectory(prefix="r04-audit-") as temporary):
            external_summary = summary.read(MAX_JSON_BYTES + 1)
            if len(external_summary) > MAX_JSON_BYTES:
                raise BenchmarkError("downloaded summary exceeds audit size limit")
            source_digest = hashlib.file_digest(source, "sha256").hexdigest()
            audit["provenance"]["observed_source_zip_sha256"] = source_digest
            require_equal(source_digest, SOURCE_ZIP_SHA256, "known frozen source ZIP SHA-256")
            artifact_digests = {
                "results_zip_sha256": hashlib.file_digest(results, "sha256").hexdigest(),
                "summary_sha256": runner.rb.sha256_bytes(external_summary),
            }
            audit["provenance"].update(artifact_digests)
            source.seek(0)
            results.seek(0)
            with zipfile.ZipFile(source) as source_zip, zipfile.ZipFile(results) as results_zip:
                verified = verify_results(results_zip, source_zip, external_summary, Path(temporary))
            verified["provenance"].update(artifact_digests)
        # Check serialization before publishing a verified record.
        json.dumps(verified, allow_nan=False)
        audit.update(verified)
    except GuardRejected as error:
        audit.update(decision="KEEP_R01", observed_guard=error.evidence, verified_arms=error.verified_arms)
        audit["errors"].append(str(error))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, SyntaxError,
            IndexError, RuntimeError, EOFError, zipfile.BadZipFile, csv.Error, zlib.error) as error:
        audit["errors"].append(f"{type(error).__name__}: {error}")

    write_cases(args.output / "cases.csv", audit["cases"])
    with (args.output / "audit.json").open("x", encoding="utf-8") as stream:
        json.dump(audit, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"{audit['status']} | {args.output / 'audit.json'}")
    return 0 if audit["status"] == "VERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
