"""Synthetic, local-only evidence fixtures for the offline R04 audit."""

import hashlib
import io
import json
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZIP_DEFLATED, ZipFile

from team_tools import audit_r04_results as audit
from team_tools import run_nmindui_pressure as runner
from team_tools.assemble_benchmark import assemble
from team_tools.benchmark import config_fingerprint, load_suite


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = "a" * 40
PREFIX = "r04-unit-fixture"
SOURCE_ROOT = f"/kaggle/working/.r04-work/{PREFIX}/source"
STAGE_ROOT = f"{SOURCE_ROOT}/artifacts/nmindui-pressure/{PREFIX}"


def encoded(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_zip(path, files):
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)


class OfflineAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # These fixed artificial values exercise the published formats. They
        # carry no actual DEV-SMALL measurements and never leave the test temp dir.
        cls.source = {
            name: (ROOT / name).read_bytes().replace(b"\r\n", b"\n")
            for name in (
                *audit.SHARED_MODULES, "configs/benchmark_manifest.yaml",
                "smart_buildings/training_set.yaml",
            )
        }
        cls.source.update({
            "smart_buildings/evaluate.py": b"# fixture only\n",
            "pyproject.toml": b'[project]\ndependencies = ["numpy==2.0.2", "numba==0.60.0"]\n',
            "uv.lock": b"# fixture lock\n",
            "team/research/nmindui_20261209/nmindui_original.py": b"# fixture only\n",
            **{name: b"# fixture only\n" for name in runner.EXTRA_SOURCE if name not in {
                *audit.SHARED_MODULES, "pyproject.toml", "uv.lock",
            }},
        })
        cls.inputs, cls.configs = {}, {}
        for scenario in runner.ROSTER:
            folder = f"smart_buildings/training_scenarios/{scenario}"
            assets = {f"{folder}/{name}": b"fixture\n" for name in runner.ASSETS}
            assets[f"{folder}/config.gin"] = (
                "weather_csv_path = 'smart_buildings/weather/fixture.csv'\n"
                f"floor_plan_filepath = '{folder}/floor_plan.npy'\n"
                f"zone_map_filepath = '{folder}/zone_map.npy'\n"
            ).encode()
            weather = {"smart_buildings/weather/fixture.csv": b"fixture weather\n"}
            cls.source.update({**assets, **weather})
            cls.inputs[scenario] = {f"{SOURCE_ROOT}/{key}": sha(data)
                                    for key, data in {**assets, **weather}.items()}
            cls.configs[scenario] = {name: sha(assets[f"{folder}/{name}"]) for name in runner.ASSETS}
        cls.manifest_sha = sha(cls.source["configs/benchmark_manifest.yaml"])
        cls.pins = {name: sha(cls.source[name]) for name in cls.source
                    if name != "configs/benchmark_manifest.yaml"}
        cls.environment = {
            "python": "3.12.8 (fixture)", "platform": "Linux-fixture",
            "executable": f"/kaggle/working/.r04-work/{PREFIX}/venv/bin/python",
            "packages": ["numba==0.60.0", "numpy==2.0.2"],
            "uv_lock_sha256": cls.pins["uv.lock"], "thread_limits": runner.rb.THREAD_LIMITS,
            "PYTHONHASHSEED": "0",
        }

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source_path = self.root / "source.zip"
        self.results_path = self.root / "results.zip"
        self.summary_path = self.root / "summary.json"
        self.output = self.root / "audit"
        write_zip(self.source_path, self.source)
        for field, value in {
            "SOURCE_ZIP_SHA256": sha(self.source_path.read_bytes()),
            "ORIGINAL_POLICY_SHA256": sha(b"# fixture only\n"),
        }.items():
            patched = patch.object(audit, field, value)
            patched.start()
            self.addCleanup(patched.stop)
        packaging = {
            "source_sha": audit.SOURCE_SHA, "source_zip_sha256": audit.SOURCE_ZIP_SHA256,
            "policy_source_sha256": {audit.ORIGINAL_POLICY: sha(b"# fixture only\n")},
        }
        self.packaging = encoded(packaging)
        patched = patch.object(audit, "SOURCE_MANIFEST_SHA256", sha(self.packaging))
        patched.start()
        self.addCleanup(patched.stop)
        self.files = self.make_results(packaging)

    def make_results(self, packaging):
        jobs, attempts, complete = [], [], {}
        stage = self.root / "producer"
        meter = b"electricity_energy_cost,natural_gas_energy_cost,carbon_emitted\n" + b"1,2,3\n" * 8640
        patch_archive = io.BytesIO()
        with ZipFile(patch_archive, "w"):
            pass
        for n, (scenario, policy) in enumerate(
            ((scenario, policy) for scenario in runner.ROSTER for policy in runner.POLICIES), 1
        ):
            job_id = f"{PREFIX}-{n:03}"
            job = runner.Job(stage / job_id, scenario, policy, 8640)
            jobs.append(job)
            job.summary.parent.mkdir(parents=True)
            candidate = policy == runner.CANDIDATE
            counters = {"occupancy_guarded_steps": 0, "occupancy_ahu_on_steps": 4}
            if candidate:
                counters.update(on_plans=4, eligible_plans=3, trimmed_plans=2,
                                modeled_fan_Wh_before=30, modeled_fan_Wh_after=20,
                                max_flow_relative_error=0.0)
            diagnostic = {
                "schema_version": 1, "helper": runner.HELPER,
                "instances": [{"policy": policy, "action_steps": 8640, "counters": counters}],
            }
            job.diagnostic.write_bytes(encoded(diagnostic))
            summary = {
                "policy": policy, "total_steps": 8640, "total_reward": -86 if candidate else -100,
                "productivity_weight": 1, "energy_weight": 1, "carbon_weight": 1,
                "total_normalized_productivity_regret": -150,
                "total_normalized_energy_cost": 78 if candidate else 120,
                "total_normalized_carbon_emission": 30,
                "diagnostic_sha256": sha(job.diagnostic.read_bytes()),
            }
            job.summary.write_bytes(encoded(summary))
            measured = job.summary.with_name("reward_components.csv")
            measured.write_bytes(meter)
            configs = [{"scenario": scenario, "hashes": self.configs[scenario]}]
            config = {
                "suite": runner.SUITE, "policy": policy, "steps": 8640,
                "manifest_sha256": self.manifest_sha, "scenarios": [scenario],
                "scenario_config_hashes": configs,
            }
            remote_job = f"{STAGE_ROOT}/{job_id}"
            receipt = {
                "status": "SUCCEEDED_FULL", "suite": runner.SUITE, "policy": policy,
                "step_count": 8640, "scenario_count_expected": 1, "workers": 1,
                "experiment_id": job_id, "commit_sha": SNAPSHOT, "simulator_sha": SNAPSHOT,
                "source_guard": "before_after_sha256_v1", "manifest_sha256": self.manifest_sha,
                "evaluator_bootstrap": runner.BOOTSTRAP, "branch": "kaggle-r04-snapshot",
                "numeric_sources_sha256": {**self.pins, **self.inputs[scenario]},
                "run_config": config, "config_hash": config_fingerprint(config),
                "scenario_configs": configs, "runtime_environment": self.environment,
                "manifest_path": f"{SOURCE_ROOT}/configs/benchmark_manifest.yaml",
                "results_dir": f"{remote_job}/results",
                "working_tree_dirty": False, "working_tree_sha256": sha(b"[]"),
                "scenario_runs": [{
                    "scenario": scenario, "status": "SUCCEEDED", "config_hashes": self.configs[scenario],
                    "return_code": 0, "runtime_wall_s": 1.0, "process_cpu_s": 0.5,
                    "summary_path": f"{remote_job}/results/{scenario}/{policy}/summary.json",
                    "summary_sha256": sha(job.summary.read_bytes()),
                }],
            }
            (job.directory / "run.json").write_bytes(encoded(receipt))
            (job.directory / "manifest.yaml").write_bytes(self.source["configs/benchmark_manifest.yaml"])
            (job.directory / "changed_files.zip").write_bytes(patch_archive.getvalue())
            (job.directory / "tracked_changes.patch").write_bytes(b"")
            attempts.append({
                "id": job_id, "scenario": scenario, "policy": policy, "steps": 8640,
                "status": "VERIFIED", "timeout_seconds": 1800, "exit_code": 0,
                "directory": remote_job, **runner._artifact_pins(job),
            })
            complete[scenario, policy] = {
                **runner._reward_metrics(summary, job, measured), "experiment_id": job_id,
                "runtime_wall_s": 1.0, "process_cpu_s": 0.5, "diagnostics": counters,
                "modeled_fan_Wh_saved": 10 if candidate else None,
            }

        _, pairs = load_suite(ROOT / "configs/benchmark_manifest.yaml", runner.SUITE, ROOT)
        assembly = assemble([job.directory for job in jobs], pairs, runner.POLICIES,
                            self.manifest_sha, SNAPSHOT, runner.SUITE, self.configs)
        driver = {
            "experiment_prefix": PREFIX, "status": "SUCCEEDED_FULL", "failure": None,
            "suite": runner.SUITE, "steps": 8640, "source_sha": SNAPSHOT,
            "manifest_sha256": self.manifest_sha, "numeric_sources_sha256": self.pins,
            "scenario_inputs_sha256": self.inputs, "scenario_config_hashes": self.configs,
            "evaluator_bootstrap": runner.BOOTSTRAP, "diagnostic_helper": runner.HELPER,
            "contract_reset_precondition": {
                "source_sha": SNAPSHOT, "status": "REQUIRES_SOURCE_BOUND_REVIEW",
                "tests": "tests/test_nmindui_pressure_trim.py",
            },
            "workers": 1, "retries": 0, "timeout_seconds": 1800, "max_wall_seconds": 14400,
            "runtime_wall_s": 23.0,
            "jobs_expected": [{key: item[key] for key in ("id", "scenario", "policy")} for item in attempts],
        }
        report = runner._report(driver, complete, runner.ROSTER, assembly)
        (stage / "driver.json").write_bytes(encoded(driver))
        (stage / "report.json").write_bytes(encoded(report))
        (stage / "assembled.json").write_bytes(encoded(assembly))
        (stage / "index.json").write_bytes(encoded({
            "attempts": attempts, "run_dirs": [item["directory"] for item in attempts],
        }))
        summary = {
            "status": "VERIFIED_FULL", "failure": None, "driver_status": "SUCCEEDED_FULL",
            "experiment_prefix": PREFIX, "mode": "full", "suite": runner.SUITE, "steps": 8640,
            "verified_arms": 10, "source": packaging, "snapshot_sha": SNAPSHOT,
            "attempts": [{key: item[key] for key in ("id", "scenario", "policy", "status", "timeout_seconds")}
                         for item in attempts],
            "cases": report["rows"], "mean_loss": report["mean_loss"],
            "relative_mean_loss_reduction": report["relative_mean_loss_reduction"],
            "gates": report["gates"], "recommendation": report["status"],
            "activation_observed": True, "contract_reset_precondition": report["contract_reset_precondition"],
            "runtime": {
                "python": "3.12.8", "platform": "Linux-fixture", "accelerator": "cpu", "threads": 1,
                "numpy": "2.0.2", "numba": "0.60.0", "declared_pins": ["numpy==2.0.2", "numba==0.60.0"],
                "workers": 1, "retries": 0, "timeout_seconds": 1800, "max_wall_seconds": 14400,
                "driver_wall_s": 23.0, "elapsed_wall_s_including_setup": 24.0,
            },
        }
        self.summary_path.write_bytes(encoded(summary))
        return {"r04-summary.json": encoded(summary), "source-manifest.json": self.packaging,
                **{f"raw/{path.relative_to(stage).as_posix()}": path.read_bytes()
                   for path in stage.rglob("*") if path.is_file()}}

    def run_audit(self):
        write_zip(self.results_path, self.files)
        status = audit.main([
            "--results-zip", str(self.results_path), "--summary", str(self.summary_path),
            "--source-zip", str(self.source_path), "--output", str(self.output),
        ])
        return status, json.loads((self.output / "audit.json").read_bytes())

    def assert_inconclusive(self):
        status, result = self.run_audit()
        self.assertEqual(status, 1)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertEqual(result["decision"], "INCONCLUSIVE")
        self.assertIsNone(result["mean"])
        self.assertTrue(result["errors"])

    def test_full_archive_resolves_kaggle_metadata_by_identity(self):
        before = self.summary_path.read_bytes()
        status, result = self.run_audit()
        self.assertEqual(status, 0)
        self.assertEqual(result["status"], "VERIFIED")
        self.assertEqual(result["decision"], "ELIGIBLE_FOR_REVIEW")
        self.assertEqual(len(result["cases"]), 5)
        self.assertAlmostEqual(result["mean"]["relative_mean_loss_reduction"], 0.14)
        self.assertEqual(result["cases"][0]["baseline"]["measured"]["total_energy_cost"], 25920.0)
        self.assertEqual(self.summary_path.read_bytes(), before)

    def test_missing_arm_does_not_emit_subset_mean(self):
        del self.files[f"raw/{PREFIX}-001/run.json"]
        self.assert_inconclusive()

    def test_detached_receipt_hash_does_not_replace_producer_hash(self):
        name = f"raw/{PREFIX}-001/run.json"
        receipt = json.loads(self.files[name])
        receipt["scenario_runs"][0]["summary_sha256"] = "b" * 64
        self.files[name] = encoded(receipt)
        index = json.loads(self.files["raw/index.json"])
        index["attempts"][0]["receipt_sha256"] = sha(self.files[name])
        self.files["raw/index.json"] = encoded(index)
        self.assert_inconclusive()

    def test_diagnostic_change_survives_neither_summary_nor_index_binding(self):
        name = f"raw/{PREFIX}-001/diagnostics.json"
        self.files[name] += b"\n"
        index = json.loads(self.files["raw/index.json"])
        index["attempts"][0]["diagnostics_sha256"] = sha(self.files[name])
        self.files["raw/index.json"] = encoded(index)
        self.assert_inconclusive()

    def make_guard_result(self):
        arm = f"raw/{PREFIX}-002"
        scenario = runner.ROSTER[0]
        policy = runner.CANDIDATE
        diag_name = f"{arm}/diagnostics.json"
        summary_name = f"{arm}/results/{scenario}/{policy}/summary.json"
        receipt_name = f"{arm}/run.json"
        diag = json.loads(self.files[diag_name])
        diag["instances"][0]["counters"]["occupancy_guarded_steps"] = 2
        self.files[diag_name] = encoded(diag)
        arm_summary = json.loads(self.files[summary_name])
        arm_summary["diagnostic_sha256"] = sha(self.files[diag_name])
        self.files[summary_name] = encoded(arm_summary)
        receipt = json.loads(self.files[receipt_name])
        receipt["scenario_runs"][0]["summary_sha256"] = sha(self.files[summary_name])
        self.files[receipt_name] = encoded(receipt)
        index = json.loads(self.files["raw/index.json"])
        guarded = index["attempts"][1]
        guarded.update(
            status="FAILED_GUARD", guarded_steps=2, receipt_sha256=sha(self.files[receipt_name]),
            summary_sha256=sha(self.files[summary_name]), diagnostics_sha256=sha(self.files[diag_name]),
        )
        guard = {
            "experiment_id": f"{PREFIX}-002", "scenario": scenario, "policy": policy,
            "guarded_steps": 2, **{key: value for key, value in guarded.items() if key.endswith("_sha256")},
        }
        unattempted = tuple(f"raw/{PREFIX}-{number:03}/" for number in range(3, 11))
        self.files = {key: value for key, value in self.files.items() if not key.startswith(unattempted)}
        index["attempts"] = index["attempts"][:2]
        index["run_dirs"] = index["run_dirs"][:1]
        self.files["raw/index.json"] = encoded(index)
        driver = json.loads(self.files["raw/driver.json"])
        driver.update(status="FAILED_GUARD", failure="policy reported 2 guarded action steps",
                      observed_guard=guard)
        self.files["raw/driver.json"] = encoded(driver)
        self.files["raw/assembled.json"] = encoded({
            "status": "INCONCLUSIVE", "driver_status": "FAILED_GUARD", "mean_loss": None,
        })
        self.files["raw/report.json"] = encoded(runner._report(driver, {}, runner.ROSTER, None))
        summary = json.loads(self.files["r04-summary.json"])
        summary.update(
            status="FAILED_GUARD", failure=driver["failure"], driver_status="FAILED_GUARD",
            verified_arms=1, cases=[], mean_loss=None, relative_mean_loss_reduction=None,
            gates=None, recommendation=None, activation_observed=False,
            attempts=[{key: item[key] for key in ("id", "scenario", "policy", "status", "timeout_seconds")}
                      for item in index["attempts"]],
        )
        self.files["r04-summary.json"] = encoded(summary)
        self.summary_path.write_bytes(self.files["r04-summary.json"])
        return diag_name

    def test_bound_guard_rejects_candidate_without_a_suite_mean(self):
        self.make_guard_result()
        status, result = self.run_audit()
        self.assertEqual(status, 1)
        self.assertEqual(result["status"], "INCONCLUSIVE")
        self.assertEqual(result["decision"], "KEEP_R01")
        self.assertIsNone(result["mean"])
        self.assertEqual(result["observed_guard"]["guarded_steps"], 2)
        self.assertEqual(result["observed_guard"]["experiment_id"], f"{PREFIX}-002")

    def test_missing_guard_diagnostic_is_inconclusive(self):
        diag = self.make_guard_result()
        del self.files[diag]
        self.assert_inconclusive()

    def test_unbound_guard_diagnostic_is_inconclusive(self):
        diag = self.make_guard_result()
        self.files[diag] += b"\n"
        self.assert_inconclusive()

    def test_unrelated_remote_summary_is_rejected_even_if_local_member_exists(self):
        name = f"raw/{PREFIX}-001/run.json"
        receipt = json.loads(self.files[name])
        receipt["scenario_runs"][0]["summary_path"] = "/does/not/belong/summary.json"
        self.files[name] = encoded(receipt)
        index = json.loads(self.files["raw/index.json"])
        index["attempts"][0]["receipt_sha256"] = sha(self.files[name])
        self.files["raw/index.json"] = encoded(index)
        self.assert_inconclusive()

    def test_substituted_source_fails_the_known_archive_digest(self):
        write_zip(self.source_path, {**self.source, "unexpected": b"altered source"})
        self.assert_inconclusive()

    def test_traversal_entry_is_rejected_before_any_copy(self):
        self.files["raw/../../escape.txt"] = b"do not extract"
        self.assert_inconclusive()
        self.assertFalse((self.root / "escape.txt").exists())

    def test_zip_rejects_symlinks_and_case_aliases(self):
        for symlink in (False, True):
            with self.subTest(symlink=symlink):
                memory = io.BytesIO()
                with ZipFile(memory, "w") as archive:
                    archive.writestr("r04-summary.json", b"{}")
                    if symlink:
                        entry = audit.zipfile.ZipInfo("raw/link")
                        entry.create_system = 3
                        entry.external_attr = (stat.S_IFLNK | 0o777) << 16
                        archive.writestr(entry, "../../outside")
                    else:
                        archive.writestr("R04-summary.json", b"{}")
                with ZipFile(memory) as archive, self.assertRaises(audit.BenchmarkError):
                    audit.archive_members(archive)
