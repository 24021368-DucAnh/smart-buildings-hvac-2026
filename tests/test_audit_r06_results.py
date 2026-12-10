"""Synthetic R06 ZIP contract fixtures adapted from test_audit_r05_results.

No simulator/controller inference. All rewards/meters are invented test values,
not score evidence; source receipts only exercise the audit interface.
"""

import csv
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZIP_DEFLATED, ZipFile

from team_tools import audit_r04_results as r04_audit
from team_tools import audit_r06_results as audit
from team_tools import build_kaggle_r06_cpu as builder
from team_tools import report_r06_results as reporter
from team_tools import run_nmindui_r06 as r06
from team_tools import run_nmindui_pressure as core
from team_tools.assemble_benchmark import assemble
from team_tools.benchmark import config_fingerprint, load_suite


ROOT = Path(__file__).resolve().parents[1]
PREFIX = "r06-unit-fixture"
SNAPSHOT = "b" * 40
REMOTE_SOURCE = f"/kaggle/working/.r06-work/{PREFIX}/source"
MANIFEST = "configs/benchmark_manifest.yaml"
WEATHER = "smart_buildings/weather/r06-audit-fixture.csv"
DEPS = ["numpy==2.0.2", "numba==0.60.0"]
TRIM_COUNTERS = {"occupancy_ahu_on_steps": 4, "occupancy_ahu_off_steps": 5, "on_plans": 4,
                 "eligible_plans": 3, "trimmed_plans": 2, "modeled_fan_Wh_before": 30,
                 "modeled_fan_Wh_after": 20, "max_flow_relative_error": 0.0}
RANK_COUNTERS = {
    "rank_evaluations": 9, "rank_changed": 2, "off_to_on": 0,
    "r06_accepted": 2, "r06_unrestricted_changes": 3, "r06_rejected_proposals": 1,
    "r06_off_kept": 2, "r06_eligible_alternatives": 5,
    "r06_max_fan_increase": 0.0, "r06_max_chiller_increase": 0.0,
    "r06_max_zone_coil_increase": 0.0, "r06_max_zone_miss_increase": 0.0,
}


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_zip(path, files):
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)


class OfflineR06AuditTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source_zip = self.root / "r06-source.zip.bin"
        self.package_manifest = self.root / "manifest.json"
        self.notebook = self.root / "kaggle-r06-cpu.ipynb"
        source = {name: b"# fixture\n" for name in (*core.EXTRA_SOURCE, *r06.EXTRA_SOURCE)}
        for name in (*r04_audit.SHARED_MODULES, *builder.R06_SOURCES, r04_audit.ORIGINAL_POLICY,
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
            "runner_module": "team_tools.run_nmindui_r06",
            "attribution": {"fixture": "Values are synthetic, including café"},
            "policy_source_sha256": {key: value for key, value in self.pins.items()
                                     if key.startswith(core.RESEARCH_DIR + "/")},
            "r06_source_sha256": {name: self.pins[name] for name in builder.R06_SOURCES},
            "protocol": {"policies": list(r06.POLICIES)},
        }
        builder.r04.write_json(self.notebook, builder.make_notebook(self.package))
        self.package_manifest.write_bytes(encode({**self.package, "notebook_sha256": sha(self.notebook.read_bytes())}))

    def make_export(self, directory, ranks=RANK_COUNTERS, baseline_trim=TRIM_COUNTERS, guard=False):
        stage = directory / "producer"
        jobs = [core.Job(stage / f"{PREFIX}-{i:03}", scenario, policy, 8640)
                for i, (scenario, policy) in enumerate(
                    ((scenario, policy) for scenario in core.ROSTER for policy in r06.POLICIES), 1)]
        identities = [{"id": job.directory.name, "scenario": job.scenario, "policy": job.policy} for job in jobs]
        manifest_sha = sha(self.benchmark_manifest)
        environment = {
            "python": "3.12.8 (fixture)", "platform": "Linux-fixture", "packages": DEPS,
            "executable": f"/kaggle/working/.r06-work/{PREFIX}/venv/bin/python",
            "uv_lock_sha256": self.pins["uv.lock"], "thread_limits": core.rb.THREAD_LIMITS,
            "PYTHONHASHSEED": "0",
        }
        driver = {
            "experiment_prefix": PREFIX, "status": "SUCCEEDED_FULL", "failure": None,
            "suite": "dev_small", "steps": 8640, "source_sha": SNAPSHOT,
            "manifest_sha256": manifest_sha, "numeric_sources_sha256": self.pins,
            "scenario_inputs_sha256": self.inputs, "scenario_config_hashes": self.configs,
            "evaluator_bootstrap": r06.BOOTSTRAP, "diagnostic_helper": r06.HELPER,
            "contract_reset_precondition": {"source_sha": SNAPSHOT, "status": "REQUIRES_SOURCE_BOUND_REVIEW",
                                           "tests": "tests/test_nmindui_pressure_trim.py"},
            "workers": 1, "retries": 0, "timeout_seconds": 1800, "max_wall_seconds": 14400,
            "runtime_wall_s": 23.0, "jobs_expected": identities,
        }
        attempts, complete = [], {}
        for job, identity in zip(jobs[:2] if guard else jobs, identities):
            job.summary.parent.mkdir(parents=True)
            candidate = job.policy == r06.CANDIDATE
            remote_job = f"{REMOTE_SOURCE}/artifacts/nmindui-pressure/{PREFIX}/{identity['id']}"
            counters = {"occupancy_guarded_steps": int(guard and candidate)}
            if candidate:
                counters.update(TRIM_COUNTERS, **ranks)
            else:
                counters.update(baseline_trim)
            job.diagnostic.write_bytes(encode({
                "schema_version": 1, "helper": r06.HELPER,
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
                "experiment_id": identity["id"], "branch": "kaggle-r06-snapshot", "commit_sha": SNAPSHOT,
                "simulator_sha": SNAPSHOT, "source_guard": "before_after_sha256_v1",
                "evaluator_bootstrap": r06.BOOTSTRAP, "manifest_sha256": manifest_sha,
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
        assembly = None if guard else assemble([job.directory for job in jobs], pairs, r06.POLICIES, manifest_sha,
                                                SNAPSHOT, "dev_small", self.configs)
        with r06.configured_core():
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
        return {"r06-summary.json": encode(summary), "source-manifest.json": encode(self.package),
                **{f"raw/{path.relative_to(stage).as_posix()}": path.read_bytes()
                   for path in stage.rglob("*") if path.is_file()}}

    def run_export(self, *, mutate=None, **fixture):
        directory = Path(tempfile.mkdtemp(dir=self.root))
        files = self.make_export(directory, **fixture)
        if mutate:
            mutate(files)
        summary = directory / "r06-summary.json"
        results = directory / "r06-results.zip"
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


    def assert_inconclusive(self, result, error=None, decision="INCONCLUSIVE"):
        status, record, rows = result
        self.assertEqual(status, 1, record)
        self.assertEqual((record["status"], record["decision"]), ("INCONCLUSIVE", decision))
        self.assertIsNone(record["mean"])
        self.assertEqual(rows, [])
        self.assertTrue(record["errors"])
        if error is not None:
            self.assertIn(error, record["errors"][0])

    def test_valid_full_export_reaches_r06_reporter(self):
        status, record, rows = self.run_export()
        self.assertEqual(status, 0, record["errors"])
        self.assertEqual(record["schema"], "r06-results-audit-v1")
        self.assertEqual((record["status"], record["decision"]), ("VERIFIED", "ELIGIBLE_FOR_REVIEW"))
        self.assertEqual(record["verified_arms"], 10)
        self.assertEqual(set(record["gates"]), r06.GATE_KEYS)
        self.assertAlmostEqual(record["mean"]["relative_mean_loss_reduction"], .14)
        self.assertEqual(len(rows), 5)
        report = reporter.validate_audit(record)
        self.assertEqual(report["schema"], "r06-results-report-v1")
        self.assertEqual(report["guard_summary"]["accepted"], 10)
        self.assertEqual(report["guard_summary"]["rejected_proposals"], 5)

    def test_complete_no_rank_change_is_verified_keep_r04(self):
        ranks = {**RANK_COUNTERS, "rank_changed": 0, "r06_accepted": 0,
                 "r06_rejected_proposals": 3}
        status, record, rows = self.run_export(ranks=ranks)
        self.assertEqual(status, 0, record["errors"])
        self.assertEqual((record["status"],record["decision"]), ("VERIFIED","KEEP_R04"))
        self.assertFalse(record["gates"]["rank_change_activation"])
        self.assertTrue(record["gates"]["component_guard"])
        self.assertEqual(reporter.validate_audit(record)["guard_summary"]["accepted"], 0)

    def test_missing_arm_never_publishes_a_mean(self):
        self.assert_inconclusive(self.run_export(mutate=lambda f:f.pop(f"raw/{PREFIX}-010/run.json")))

    def test_source_manifest_bytes_are_bound_not_just_parsed_fields(self):
        def mutate(files): files["source-manifest.json"] += b"\n"
        self.assert_inconclusive(self.run_export(mutate=mutate), "source manifest bytes")

    def test_wrong_snapshot_receipt_branch_is_rejected(self):
        def mutate(files):
            key=f"raw/{PREFIX}-002/run.json"
            record=json.loads(files[key]);record["branch"]="kaggle-r05-snapshot"
            files[key]=encode(record)
            index=json.loads(files['raw/index.json'])
            next(a for a in index['attempts'] if a['id']==f'{PREFIX}-002')['receipt_sha256']=sha(files[key])
            files['raw/index.json']=encode(index)
        self.assert_inconclusive(self.run_export(mutate=mutate), 'branch')

    def test_missing_and_wrong_type_gate_cannot_be_claimed(self):
        for change in (lambda g:g.pop("component_guard"),
                       lambda g:g.update(component_guard=1),
                       lambda g:g.update(extra=True)):
            with self.subTest(change=repr(change)):
                def mutate(files):
                    for key in ("r06-summary.json","raw/report.json"):
                        record=json.loads(files[key]);change(record["gates"]);files[key]=encode(record)
                self.assert_inconclusive(self.run_export(mutate=mutate))

    def test_outer_summary_cannot_disagree_with_recomputed_gain(self):
        def mutate(files):
            record=json.loads(files["r06-summary.json"])
            record["relative_mean_loss_reduction"] = .99
            files["r06-summary.json"]=encode(record)
        self.assert_inconclusive(self.run_export(mutate=mutate))

    def test_tampered_diagnostics_rejected_even_if_hash_bindings_are_refreshed(self):
        for key,value in (("off_to_on",1),("r06_accepted",99),
                          ("r06_max_zone_coil_increase",1e-15),
                          ("r06_rejected_proposals",True)):
            with self.subTest(counter=key):
                def mutate(files): self.rebind_counter(files,key,value)
                self.assert_inconclusive(self.run_export(mutate=mutate),
                                         key if type(value) is bool else "component guard")

    def rebind_counter(self, files, key, value):
        """Refresh hashes so the diagnostic validator, not a stale hash, rejects."""
        arm=f"{PREFIX}-002"
        diag=f"raw/{arm}/diagnostics.json"
        summary=next(n for n in files if n.startswith(f"raw/{arm}/results/") and n.endswith('/summary.json'))
        receipt=f"raw/{arm}/run.json"
        data=json.loads(files[diag]);data['instances'][0]['counters'][key]=value
        files[diag]=encode(data)
        data=json.loads(files[summary]);data['diagnostic_sha256']=sha(files[diag])
        files[summary]=encode(data)
        data=json.loads(files[receipt]);data['scenario_runs'][0]['summary_sha256']=sha(files[summary])
        files[receipt]=encode(data)
        data=json.loads(files['raw/index.json'])
        attempt=next(row for row in data['attempts'] if row['id']==arm)
        attempt.update(diagnostics_sha256=sha(files[diag]),summary_sha256=sha(files[summary]),
                       receipt_sha256=sha(files[receipt]))
        files['raw/index.json']=encode(data)

    def test_notebook_literal_cannot_change_by_rehashing_outer_notebook(self):
        notebook=json.loads(self.notebook.read_bytes())
        cell=next(c for c in notebook['cells'] if c['id']=='helpers')
        cell['source'][0]=cell['source'][0].replace(self.package['source_sha'],'f'*40)
        self.notebook.write_bytes(encode(notebook))
        self.package_manifest.write_bytes(encode({**self.package,'notebook_sha256':sha(self.notebook.read_bytes())}))
        self.assert_inconclusive(self.run_export())

    def test_guard_event_takes_precedence_and_profiles_are_restored(self):
        old={k:getattr(r04_audit,k) for k in ('SOURCE_SHA','SUMMARY_MEMBER','AUDIT_SCHEMA','verify_arm','SHARED_MODULES')}
        old_report,old_policies=core._report,core.POLICIES
        result=self.run_export(ranks={},guard=True)
        self.assert_inconclusive(result,'guarded action steps',decision='KEEP_R04')
        self.assertEqual(result[1]['verified_arms'],1)
        self.assertEqual(result[1]['observed_guard']['guarded_steps'],1)
        self.assertTrue(all(getattr(r04_audit,k) is value for k,value in old.items()))
        self.assertIs(core._report,old_report)
        self.assertIs(core.POLICIES,old_policies)


if __name__ == '__main__':
    unittest.main()
