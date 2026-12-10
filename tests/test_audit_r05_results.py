"""Synthetic exports exercise the R05 audit without a simulator or Kaggle."""

import csv
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZIP_DEFLATED, ZipFile

from team_tools import audit_r04_results as r04_audit
from team_tools import audit_r05_results as audit
from team_tools import build_kaggle_r05_cpu as builder
from team_tools import report_r05_results as reporter
from team_tools import run_nmindui_r05 as r05
from team_tools import run_nmindui_pressure as core
from team_tools.assemble_benchmark import assemble
from team_tools.benchmark import config_fingerprint, load_suite


ROOT = Path(__file__).resolve().parents[1]
PREFIX = "r05-unit-fixture"
SNAPSHOT = "b" * 40
REMOTE_SOURCE = f"/kaggle/working/.r05-work/{PREFIX}/source"
MANIFEST = "configs/benchmark_manifest.yaml"
WEATHER = "smart_buildings/weather/r05-audit-fixture.csv"
DEPS = ["numpy==2.0.2", "numba==0.60.0"]
TRIM_COUNTERS = {"occupancy_ahu_on_steps": 4, "occupancy_ahu_off_steps": 5, "on_plans": 4,
                 "eligible_plans": 3, "trimmed_plans": 2, "modeled_fan_Wh_before": 30,
                 "modeled_fan_Wh_after": 20, "max_flow_relative_error": 0.0}
RANK_COUNTERS = {"rank_evaluations": 9, "rank_changed": 2, "off_to_on": 1}


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_zip(path, files):
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)


class OfflineR05AuditTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source_zip = self.root / "r05-source.zip.bin"
        self.package_manifest = self.root / "manifest.json"
        self.notebook = self.root / "kaggle-r05-cpu.ipynb"
        source = {name: b"# fixture\n" for name in (*core.EXTRA_SOURCE, *r05.EXTRA_SOURCE)}
        for name in (*r04_audit.SHARED_MODULES, *builder.R05_SOURCES, r04_audit.ORIGINAL_POLICY,
                     f"{core.RESEARCH_DIR}/policy.py", f"{core.RESEARCH_DIR}/pressure_trim.py",
                     MANIFEST, "smart_buildings/training_set.yaml"):
            source[name] = (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
        source["pyproject.toml"] = f"[project]\ndependencies = {json.dumps(DEPS)}\n".encode()
        source[WEATHER] = b"fixture weather\n"
        self.inputs, self.configs = {}, {}
        for scenario in core.ROSTER:
            folder = f"smart_buildings/training_scenarios/{scenario}"
            assets = {name: b"fixture\n" for name in core.ASSETS}
            assets["config.gin"] = (
                f"weather_csv_path = '{WEATHER}'\n"
                f"floor_plan_filepath = '{folder}/floor_plan.npy'\n"
                f"zone_map_filepath = '{folder}/zone_map.npy'\n"
            ).encode()
            source.update({f"{folder}/{name}": data for name, data in assets.items()})
            self.configs[scenario] = {name: sha(data) for name, data in assets.items()}
            self.inputs[scenario] = {f"{REMOTE_SOURCE}/{folder}/{name}": sha(data)
                                     for name, data in assets.items()}
            self.inputs[scenario][f"{REMOTE_SOURCE}/{WEATHER}"] = sha(source[WEATHER])
        write_zip(self.source_zip, source)
        self.pins = {name: sha(data) for name, data in source.items() if name != MANIFEST}
        self.benchmark_manifest = source[MANIFEST]
        self.package = {
            "source_sha": "a" * 40, "source_zip": self.source_zip.name,
            "source_zip_sha256": sha(self.source_zip.read_bytes()), "notebook": self.notebook.name,
            "runner_module": "team_tools.run_nmindui_r05",
            "attribution": {"fixture": "Values are synthetic, including café"},
            "policy_source_sha256": {key: value for key, value in self.pins.items()
                                     if key.startswith(core.RESEARCH_DIR + "/")},
            "r05_source_sha256": {name: self.pins[name] for name in builder.R05_SOURCES},
            "protocol": {"policies": list(r05.POLICIES)},
        }
        builder.r04.write_json(self.notebook, builder.make_notebook(self.package))
        self.package_manifest.write_bytes(encode({**self.package, "notebook_sha256": sha(self.notebook.read_bytes())}))

    def make_export(self, directory, ranks=RANK_COUNTERS, baseline_trim=TRIM_COUNTERS, guard=False):
        stage = directory / "producer"
        jobs = [core.Job(stage / f"{PREFIX}-{i:03}", scenario, policy, 8640)
                for i, (scenario, policy) in enumerate(
                    ((scenario, policy) for scenario in core.ROSTER for policy in r05.POLICIES), 1)]
        identities = [{"id": job.directory.name, "scenario": job.scenario, "policy": job.policy} for job in jobs]
        manifest_sha = sha(self.benchmark_manifest)
        environment = {
            "python": "3.12.8 (fixture)", "platform": "Linux-fixture", "packages": DEPS,
            "executable": f"/kaggle/working/.r05-work/{PREFIX}/venv/bin/python",
            "uv_lock_sha256": self.pins["uv.lock"], "thread_limits": core.rb.THREAD_LIMITS,
            "PYTHONHASHSEED": "0",
        }
        driver = {
            "experiment_prefix": PREFIX, "status": "SUCCEEDED_FULL", "failure": None,
            "suite": "dev_small", "steps": 8640, "source_sha": SNAPSHOT,
            "manifest_sha256": manifest_sha, "numeric_sources_sha256": self.pins,
            "scenario_inputs_sha256": self.inputs, "scenario_config_hashes": self.configs,
            "evaluator_bootstrap": r05.BOOTSTRAP, "diagnostic_helper": r05.HELPER,
            "contract_reset_precondition": {"source_sha": SNAPSHOT, "status": "REQUIRES_SOURCE_BOUND_REVIEW",
                                           "tests": "tests/test_nmindui_pressure_trim.py"},
            "workers": 1, "retries": 0, "timeout_seconds": 1800, "max_wall_seconds": 14400,
            "runtime_wall_s": 23.0, "jobs_expected": identities,
        }
        attempts, complete = [], {}
        for job, identity in zip(jobs[:2] if guard else jobs, identities):
            job.summary.parent.mkdir(parents=True)
            candidate = job.policy == r05.CANDIDATE
            remote_job = f"{REMOTE_SOURCE}/artifacts/nmindui-pressure/{PREFIX}/{identity['id']}"
            counters = {"occupancy_guarded_steps": int(guard and candidate)}
            if candidate:
                counters.update(TRIM_COUNTERS, **ranks)
            else:
                counters.update(baseline_trim)
            job.diagnostic.write_bytes(encode({
                "schema_version": 1, "helper": r05.HELPER,
                "instances": [{"policy": job.policy, "action_steps": 8640, "counters": counters}],
            }))
            summary = {
                "policy": job.policy, "total_steps": 8640, "total_reward": -86 if candidate else -100,
                "productivity_weight": 1, "energy_weight": 1, "carbon_weight": 1,
                "total_normalized_productivity_regret": -150, "total_normalized_carbon_emission": 30,
                "total_normalized_energy_cost": 78 if candidate else 120,
                "diagnostic_sha256": sha(job.diagnostic.read_bytes()),
            }
            job.summary.write_bytes(encode(summary))
            meter = job.summary.with_name("reward_components.csv")
            meter.write_bytes(b"electricity_energy_cost,natural_gas_energy_cost,carbon_emitted\n" + b"1,2,3\n" * 8640)
            config = {"suite": "dev_small", "policy": job.policy, "steps": 8640, "manifest_sha256": manifest_sha,
                      "scenarios": [job.scenario], "scenario_config_hashes": [
                          {"scenario": job.scenario, "hashes": self.configs[job.scenario]},
                      ]}
            (job.directory / "run.json").write_bytes(encode({
                "status": "SUCCEEDED_FULL", "suite": "dev_small", "policy": job.policy,
                "step_count": 8640, "scenario_count_expected": 1, "workers": 1,
                "experiment_id": identity["id"], "branch": "kaggle-r05-snapshot", "commit_sha": SNAPSHOT,
                "simulator_sha": SNAPSHOT, "source_guard": "before_after_sha256_v1",
                "evaluator_bootstrap": r05.BOOTSTRAP, "manifest_sha256": manifest_sha,
                "numeric_sources_sha256": {**self.pins, **self.inputs[job.scenario]},
                "run_config": config, "config_hash": config_fingerprint(config),
                "scenario_configs": config["scenario_config_hashes"], "working_tree_dirty": False,
                "working_tree_sha256": sha(b"[]"), "runtime_environment": environment,
                "manifest_path": f"{REMOTE_SOURCE}/{MANIFEST}", "results_dir": f"{remote_job}/results",
                "scenario_runs": [{
                    "scenario": job.scenario, "status": "SUCCEEDED", "config_hashes": self.configs[job.scenario],
                    "return_code": 0, "runtime_wall_s": 1.0, "process_cpu_s": 0.5,
                    "summary_path": f"{remote_job}/results/{job.scenario}/{job.policy}/summary.json",
                    "summary_sha256": sha(job.summary.read_bytes()),
                }],
            }))
            (job.directory / "manifest.yaml").write_bytes(self.benchmark_manifest)
            (job.directory / "tracked_changes.patch").write_bytes(b"")
            with ZipFile(job.directory / "changed_files.zip", "w"):
                pass
            bindings = core._artifact_pins(job)
            attempt = {**identity, "status": "VERIFIED", "steps": 8640, "exit_code": 0,
                       "directory": remote_job, "timeout_seconds": 1800, **bindings}
            attempts.append(attempt)
            if guard and candidate:
                attempt.update(status="FAILED_GUARD", guarded_steps=1)
                driver.update(status="FAILED_GUARD", failure="policy reported 1 guarded action steps",
                              observed_guard={"experiment_id": identity["id"], "scenario": job.scenario,
                                              "policy": job.policy, "guarded_steps": 1, **bindings})
                continue
            complete[job.scenario, job.policy] = {
                **core._reward_metrics(summary, job, meter), "experiment_id": identity["id"],
                "runtime_wall_s": 1.0, "process_cpu_s": 0.5, "diagnostics": counters,
                "modeled_fan_Wh_saved": 10 if candidate else None,
            }
        _, pairs = load_suite(ROOT / MANIFEST, "dev_small", ROOT)
        assembly = None if guard else assemble([job.directory for job in jobs], pairs, r05.POLICIES, manifest_sha,
                                                SNAPSHOT, "dev_small", self.configs)
        with r05.configured_core():
            report = core._report(driver, complete, core.ROSTER, assembly)
        stage.joinpath("driver.json").write_bytes(encode(driver))
        stage.joinpath("report.json").write_bytes(encode(report))
        stage.joinpath("assembled.json").write_bytes(encode(assembly if assembly is not None else {
            "status": "INCONCLUSIVE", "driver_status": "FAILED_GUARD", "mean_loss": None,
        }))
        stage.joinpath("index.json").write_bytes(encode({
            "attempts": attempts, "run_dirs": [attempt["directory"] for attempt in attempts
                                              if attempt["status"] == "VERIFIED"],
        }))
        summary = {
            "status": "FAILED_GUARD" if guard else "VERIFIED_FULL", "mode": "full", "suite": "dev_small",
            "failure": driver["failure"], "driver_status": driver["status"], "experiment_prefix": PREFIX,
            "steps": 8640, "verified_arms": len(complete), "source": self.package, "snapshot_sha": SNAPSHOT,
            "attempts": [{key: item[key] for key in ("id", "scenario", "policy", "status", "timeout_seconds")}
                         for item in attempts],
            "cases": report["rows"], "mean_loss": report["mean_loss"],
            "relative_mean_loss_reduction": report["relative_mean_loss_reduction"],
            "gates": report["gates"], "recommendation": None if guard else report["status"],
            "activation_observed": report["activation_observed"],
            "contract_reset_precondition": report["contract_reset_precondition"],
            "runtime": {"python": "3.12.8", "platform": "Linux-fixture", "accelerator": "cpu", "threads": 1,
                        "numpy": "2.0.2", "numba": "0.60.0", "declared_pins": DEPS, "workers": 1,
                        "retries": 0, "timeout_seconds": 1800, "max_wall_seconds": 14400,
                        "driver_wall_s": 23.0, "elapsed_wall_s_including_setup": 24.0},
        }
        return {"r05-summary.json": encode(summary), "source-manifest.json": encode(self.package),
                **{f"raw/{path.relative_to(stage).as_posix()}": path.read_bytes()
                   for path in stage.rglob("*") if path.is_file()}}

    def run_export(self, *, mutate=None, **fixture):
        directory = Path(tempfile.mkdtemp(dir=self.root))
        files = self.make_export(directory, **fixture)
        if mutate:
            mutate(files)
        summary = directory / "r05-summary.json"
        results = directory / "r05-results.zip"
        output = directory / "audit"
        summary.write_bytes(files[summary.name])
        write_zip(results, files)
        pristine = [sha(path.read_bytes()) for path in (summary, results, self.source_zip)]
        status = audit.main(["--results-zip", str(results), "--summary", str(summary),
                             "--source-zip", str(self.source_zip), "--package-manifest", str(self.package_manifest),
                             "--output", str(output)])
        self.assertEqual(pristine, [sha(path.read_bytes()) for path in (summary, results, self.source_zip)])
        rows = list(csv.DictReader(io.StringIO((output / "cases.csv").read_text(encoding="utf-8"))))
        return status, json.loads((output / "audit.json").read_bytes()), rows

    def test_full_export_has_verified_official_means(self):
        status, record, rows = self.run_export()
        self.assertEqual(status, 0, record["errors"])
        self.assertEqual(record["schema"], "r05-results-audit-v1")
        self.assertEqual((record["status"], record["decision"]), ("VERIFIED", "ELIGIBLE_FOR_REVIEW"))
        self.assertEqual((record["suite"], record["steps"], record["verified_arms"]), ("dev_small", 8640, 10))
        self.assertAlmostEqual(record["mean"]["relative_mean_loss_reduction"], 0.14)
        self.assertAlmostEqual(record["mean"]["loss"][r05.BASELINE], 100 / 8640)
        self.assertAlmostEqual(record["mean"]["loss"][r05.CANDIDATE], 86 / 8640)
        self.assertEqual(record["cases"][0]["delta_measured"]["total_energy_cost"], 0)
        self.assertEqual(len(rows), 5)
        self.assertEqual(record["provenance"]["source_manifest_sha256"], sha(encode(self.package)))
        report = reporter.validate_audit(record)
        self.assertEqual(report["schema"], "r05-results-report-v1")
        self.assertEqual(report["decision"], "ELIGIBLE_FOR_REVIEW")
        self.assertEqual(report["cases"][0]["baseline"]["diagnostics"]["trimmed_plans"], 2)

    def test_full_without_rank_change_still_verifies_and_keeps_r04(self):
        status, record, rows = self.run_export(ranks={**RANK_COUNTERS, "rank_changed": 0, "off_to_on": 0})
        self.assertEqual(status, 0, record["errors"])
        self.assertEqual((record["status"], record["decision"]), ("VERIFIED", "KEEP_R04"))
        self.assertIs(record["gates"]["rank_change_activation"], False)
        self.assertIsNotNone(record["mean"])
        self.assertEqual(len(rows), 5)

    def test_missing_arm_publishes_no_mean(self):
        self.assert_inconclusive(self.run_export(mutate=lambda files: files.pop(f"raw/{PREFIX}-010/run.json")))

    def test_source_manifest_byte_change_publishes_no_mean(self):
        def change_manifest(files):
            files["source-manifest.json"] += b"\n"

        self.assert_inconclusive(self.run_export(mutate=change_manifest), "source manifest bytes")

    def test_rehashed_notebook_with_different_manifest_literal_is_rejected(self):
        notebook = json.loads(self.notebook.read_bytes())
        helpers = next(cell for cell in notebook["cells"] if cell["id"] == "helpers")
        helpers["source"][0] = helpers["source"][0].replace(self.package["source_sha"], "f" * 40)
        self.notebook.write_bytes(encode(notebook))
        self.package_manifest.write_bytes(encode({**self.package, "notebook_sha256": sha(self.notebook.read_bytes())}))
        self.assert_inconclusive(self.run_export(), "manifest")

    def test_malformed_rank_counters_are_inconclusive_even_with_complete_receipts(self):
        malformed = ({"rank_evaluations": 9, "off_to_on": 1}, {**RANK_COUNTERS, "off_to_on": -1},
                     {**RANK_COUNTERS, "rank_evaluations": 10}, {**RANK_COUNTERS, "rank_changed": True})
        for ranks in malformed:
            with self.subTest(ranks=ranks):
                self.assert_inconclusive(self.run_export(ranks=ranks), "rank")

    def test_malformed_baseline_diagnostics_are_inconclusive_even_with_bound_receipts(self):
        variants = (
            ({key: value for key, value in TRIM_COUNTERS.items() if key != "on_plans"}, "on_plans"),
            ({**TRIM_COUNTERS, "occupancy_ahu_on_steps": 4.0}, "occupancy_ahu_on_steps"),
            ({**TRIM_COUNTERS, "occupancy_ahu_off_steps": -1}, "trim counters"),
            ({**TRIM_COUNTERS, "eligible_plans": 1}, "trim counters"),
            ({**TRIM_COUNTERS, "modeled_fan_Wh_before": -1}, "modeled_fan_Wh_before"),
            ({**TRIM_COUNTERS, "modeled_fan_Wh_after": 31}, "fan or airflow"),
            ({**TRIM_COUNTERS, "max_flow_relative_error": 3e-6}, "fan or airflow"),
        )
        for diagnostics, message in variants:
            with self.subTest(message=message, diagnostics=diagnostics):
                self.assert_inconclusive(self.run_export(baseline_trim=diagnostics), message)

    def test_full_gate_evidence_requires_boolean_values(self):
        def change_gate(files):
            report = json.loads(files["raw/report.json"])
            report["gates"]["rank_change_activation"] = 1
            files["raw/report.json"] = encode(report)

        self.assert_inconclusive(self.run_export(mutate=change_gate), "rank_change_activation")

    def test_bound_guard_keeps_r04_and_restores_default_profile(self):
        default_verify_arm = r04_audit.verify_arm
        default_report = core._report
        default_dependencies = r04_audit.SHARED_MODULES
        result = self.run_export(ranks={}, guard=True)
        self.assert_inconclusive(result, "guarded action steps", decision="KEEP_R04")
        self.assertEqual(result[1]["verified_arms"], 1)
        self.assertEqual(result[1]["observed_guard"]["guarded_steps"], 1)
        self.assertEqual(r04_audit.SOURCE_SHA, "6cd9e21959cf7f833c32b432104d6a9dd71c4fb1")
        self.assertEqual(r04_audit.SUMMARY_MEMBER, "r04-summary.json")
        self.assertEqual(r04_audit.AUDIT_SCHEMA, "r04-results-audit-v1")
        self.assertIs(r04_audit.verify_arm, default_verify_arm)
        self.assertIs(r04_audit.SHARED_MODULES, default_dependencies)
        self.assertIs(core._report, default_report)
        self.assertEqual(core.POLICIES, ("team3_heat_balance_r01", "team3_flow_pressure_r04"))

    def assert_inconclusive(self, result, error=None, decision="INCONCLUSIVE"):
        status, record, rows = result
        self.assertEqual(status, 1, record)
        self.assertEqual((record["status"], record["decision"]), ("INCONCLUSIVE", decision))
        self.assertIsNone(record["mean"])
        self.assertEqual(rows, [])
        self.assertTrue(record["errors"])
        if error is not None:
            self.assertIn(error, record["errors"][0])


if __name__ == "__main__":
    unittest.main()
