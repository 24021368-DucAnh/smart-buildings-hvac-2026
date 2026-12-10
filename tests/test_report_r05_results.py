"""Synthetic contract fixtures used only in temporary test directories."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from team_tools import report_r05_results as reporter


BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_post_trim_rank_r05"
ROSTER = (
    "building_train_1/fairbanks_1",
    "building_train_2/denver_8",
    "building_train_4/phoenix_8",
    "building_train_5/atlanta_6",
    "building_train_7/singapore_6",
)
PRIVATE = "https://example.invalid/account/C:/Users/Private"


def audit_fixture(rank_changed=True):
    """An invented, internally consistent audit with a comfort and gas tradeoff."""
    cases = []
    policy_files = ("nmindui_original.py", "policy.py", "pressure_trim.py", "rank_trim.py")
    for index, scenario in enumerate(ROSTER, 1):
        case = {"scenario": scenario}
        for arm, candidate in (("baseline", False), ("candidate", True)):
            comfort = 0.0010005 if candidate and index == 1 else 0.001
            cost = 0.0048 if candidate else 0.005
            carbon = index * 0.001
            reward = -(comfort + cost + carbon) * 8640
            counters = {
                "occupancy_guarded_steps": 0, "occupancy_ahu_on_steps": 20,
                "occupancy_ahu_off_steps": 8640 * 4 - 20, "on_plans": 20,
                "eligible_plans": 5, "trimmed_plans": 4, "max_flow_relative_error": 0,
                "modeled_fan_Wh_before": 100, "modeled_fan_Wh_after": 90,
            }
            if candidate:
                counters.update(rank_evaluations=30, rank_changed=int(rank_changed), off_to_on=0)
            case[arm] = {
                "experiment_id": f"r05-fixture-{2 * index - int(not candidate):03}",
                "total_reward": reward, "loss": abs(reward / 8640),
                "weighted_comfort_loss": comfort, "weighted_cost_loss": cost,
                "weighted_carbon_loss": carbon,
                "weighted_loss_totals": {"comfort": comfort * 8640, "cost": cost * 8640,
                                         "carbon": carbon * 8640},
                "raw_component_residual": 0.0, "runtime_wall_s": 50.0, "process_cpu_s": 49.5,
                "modeled_fan_Wh_saved": 10 if candidate else None, "diagnostics": counters,
                "measured": {"electricity_energy_cost": 11.0 if candidate else 12.0,
                             "natural_gas_energy_cost": 4.25 if candidate else 4.0,
                             "total_energy_cost": 15.25 if candidate else 16.0,
                             "total_carbon_emitted": 40.0 if candidate else 41.0},
                "private_meter_path": PRIVATE,
            }
        baseline, candidate = case["baseline"], case["candidate"]
        for metric in ("loss", "weighted_comfort_loss", "weighted_cost_loss", "weighted_carbon_loss"):
            case[f"delta_{metric}"] = candidate[metric] - baseline[metric]
        case["delta_measured"] = {key: value - baseline["measured"][key]
                                  for key, value in candidate["measured"].items()}
        cases.append(case)
    mean_r04, mean_r05 = (sum(case[key]["loss"] for case in cases) / 5
                          for key in ("baseline", "candidate"))
    policy_pins = {f"team/research/nmindui_20261209/{name}": "1" * 64 for name in policy_files}
    policy_pins["team/research/nmindui_20261209/nmindui_original.py"] = (
        "43c20dde6ed3a8d9c8afa4736e16a4dbc4e7ec39b43496e60ff9ef0189b33f0b"
    )
    arm_pins = {
        case[arm]["experiment_id"]: {
            "receipt_sha256": "a" * 64, "summary_sha256": "b" * 64,
            "diagnostics_sha256": "c" * 64, "measured_components_sha256": "d" * 64,
            "manifest_snapshot_sha256": "e" * 64,
        } for case in cases for arm in ("baseline", "candidate")
    }
    return {
        "schema": "r05-results-audit-v1", "status": "VERIFIED", "suite": "dev_small",
        "steps": 8640, "verified_arms": 10, "errors": [], "cases": cases,
        "decision": "ELIGIBLE_FOR_REVIEW" if rank_changed else "KEEP_R04",
        "gates": {"relative_mean_loss_reduction": True, "per_case_total_loss_regression": True,
                  "per_case_comfort_regression": True, "activation": True,
                  "source_and_input_provenance": True, "rank_change_activation": rank_changed},
        "mean": {"loss": {BASELINE: mean_r04, CANDIDATE: mean_r05},
                 "delta_loss": mean_r05 - mean_r04,
                 "relative_mean_loss_reduction": (mean_r04 - mean_r05) / mean_r04},
        "provenance": {
            "source_sha": "2" * 40, "snapshot_sha": "3" * 40, "source_zip_sha256": "4" * 64,
            "source_manifest_sha256": "5" * 64, "benchmark_manifest_sha256": "e" * 64,
            "results_zip_sha256": "6" * 64, "summary_sha256": "7" * 64,
            "package_manifest_sha256": "8" * 64, "package_notebook_sha256": "9" * 64,
            "expected_source_zip_sha256": "4" * 64, "observed_source_zip_sha256": "4" * 64,
            "policy_source_sha256": policy_pins, "arm_artifact_sha256": arm_pins,
            "experiment_prefix": "r05-fixture", "input_files_verified_by_case": dict.fromkeys(ROSTER, 5),
            "numeric_source_files_verified": 100, "strict_assembly": "VERIFIED_FULL_SUITE_ASSEMBLY",
            "runtime": {"driver_wall_s": 510.0, "elapsed_wall_s_including_setup": 520.0,
                        "setup_url": PRIVATE},
            "other_metadata": {PRIVATE: PRIVATE},
        },
    }


class ReportR05ResultsTest(unittest.TestCase):
    def test_verified_export_contains_two_pngs_and_portable_evidence(self):
        fixture = audit_fixture()
        with tempfile.TemporaryDirectory() as temporary:
            audit_path = Path(temporary) / "audit.json"
            audit_path.write_text(json.dumps(fixture), encoding="utf-8")
            output = Path(temporary) / "export"
            self.assertEqual(reporter.main(["--audit", str(audit_path), "--output", str(output)]), 0)
            self.assertEqual({path.name for path in output.iterdir()}, {
                "R05_RESULTS.md", "R05_RESULTS.json", "loss_delta.png", "component_delta.png",
                "export_manifest.json",
            })
            markdown = (output / "R05_RESULTS.md").read_text(encoding="utf-8")
            portable = (output / "R05_RESULTS.json").read_text(encoding="utf-8")
            manifest = json.loads((output / "export_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["input_audit_sha256"], hashlib.sha256(audit_path.read_bytes()).hexdigest())
            self.assertEqual(manifest["source_hashes"]["source_zip_sha256"], "4" * 64)
            self.assertEqual(manifest["source_hashes"]["package_notebook_sha256"], "9" * 64)
            self.assertEqual(json.loads(portable)["mean"], fixture["mean"])
            self.assertIn("ELIGIBLE_FOR_REVIEW", markdown)
            self.assertIn("+1.25", markdown)  # Total natural-gas cost increases over the five cases.
            self.assertIn(str(fixture["cases"][0]["delta_weighted_comfort_loss"]), markdown)
            self.assertIn("8,640", markdown)
            for path in (output / "loss_delta.png", output / "component_delta.png"):
                self.assertEqual(path.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
                self.assertEqual(manifest["files_sha256"][path.name], hashlib.sha256(path.read_bytes()).hexdigest())
            for payload in (markdown, portable, json.dumps(manifest)):
                self.assertNotIn(PRIVATE, payload)
                self.assertNotIn("r05-fixture", payload)
            before = (output / "R05_RESULTS.md").read_bytes()
            self.assertEqual(reporter.main(["--audit", str(audit_path), "--output", str(output)]), 1)
            self.assertEqual((output / "R05_RESULTS.md").read_bytes(), before)

    def test_verified_keep_r04_preserves_a_failed_activation_gate(self):
        data = reporter.validate_audit(audit_fixture(rank_changed=False))
        self.assertEqual(data["decision"], "KEEP_R04")
        self.assertIn("KEEP_R04", reporter.render_markdown(data))
        self.assertFalse(data["gates"]["rank_change_activation"])

    def test_gain_gate_uses_case_means_at_the_threshold(self):
        value = audit_fixture()
        actual_candidate_loss = 0.9990000000000004
        for case in value["cases"]:
            for arm, loss in (("baseline", 1.0), ("candidate", actual_candidate_loss)):
                total = -loss * 8640
                case[arm].update(loss=loss, total_reward=total, weighted_cost_loss=loss,
                                 weighted_comfort_loss=0.0, weighted_carbon_loss=0.0,
                                 weighted_loss_totals={"comfort": 0.0, "cost": -total, "carbon": 0.0})
            case.update(delta_loss=actual_candidate_loss - 1, delta_weighted_cost_loss=actual_candidate_loss - 1,
                        delta_weighted_comfort_loss=0.0, delta_weighted_carbon_loss=0.0)
        # The declared mean is within float tolerance, but puts gain over the gate.
        declared_candidate_loss = 0.999
        value["mean"] = {"loss": {BASELINE: 1.0, CANDIDATE: declared_candidate_loss},
                         "delta_loss": declared_candidate_loss - 1,
                         "relative_mean_loss_reduction": 1 - declared_candidate_loss}
        with self.assertRaisesRegex(reporter.ReportError, "decision gates disagree"):
            reporter.validate_audit(value)
        value["gates"]["relative_mean_loss_reduction"] = False
        value["decision"] = "KEEP_R04"
        data = reporter.validate_audit(value)
        derived_candidate_loss = sum(case["candidate"]["loss"] for case in value["cases"]) / 5
        self.assertEqual(data["mean"]["loss"][CANDIDATE], derived_candidate_loss)
        self.assertEqual(data["mean"]["delta_loss"], derived_candidate_loss - 1)
        self.assertLess(data["mean"]["relative_mean_loss_reduction"], 0.001)

    def test_requires_complete_package_bindings(self):
        for pin in ("package_manifest_sha256", "package_notebook_sha256",
                    "expected_source_zip_sha256", "observed_source_zip_sha256"):
            with self.subTest(missing=pin):
                value = audit_fixture()
                del value["provenance"][pin]
                with self.assertRaisesRegex(reporter.ReportError, pin):
                    reporter.validate_audit(value)

    def test_rejects_inconsistent_or_incomplete_audit(self):
        hazards = (
            lambda value: value.update(schema="r04-results-audit-v1"),
            lambda value: value.update(errors=["guard recorded"], decision="KEEP_R04"),
            lambda value: value.update(observed_guard={"guarded_steps": 1}),
            lambda value: value.update(verified_arms=9),
            lambda value: value.update(steps=288),
            lambda value: value["cases"][0].update(scenario=ROSTER[-1]),
            lambda value: value["cases"][0].update(delta_loss=0),
            lambda value: value["cases"][0]["candidate"].update(weighted_comfort_loss=0.1),
            lambda value: value["cases"][0]["candidate"].update(total_reward=-10),
            lambda value: value["cases"][0]["candidate"]["measured"].update(total_energy_cost=11),
            lambda value: value["cases"][0]["delta_measured"].update(natural_gas_energy_cost=0),
            lambda value: value["cases"][0]["candidate"]["diagnostics"].update(rank_changed=31),
            lambda value: value["cases"][0]["baseline"]["diagnostics"].update(occupancy_guarded_steps=1),
            lambda value: value["cases"][0]["baseline"]["diagnostics"].update(max_flow_relative_error=1e-4),
            lambda value: value["cases"][0]["baseline"].update(process_cpu_s=float("nan")),
            lambda value: value["cases"][0]["baseline"].update(policy=CANDIDATE),
            lambda value: value["mean"]["loss"].update(team3_heat_balance_r01=0.01),
            lambda value: value["mean"].update(relative_mean_loss_reduction=0.50),
            lambda value: value["gates"].clear(),
            lambda value: value["gates"].update(rank_change_activation=False),
            lambda value: value.update(decision="KEEP_R04"),
            lambda value: value["provenance"].update(snapshot_sha=PRIVATE),
            lambda value: value["provenance"].update(observed_source_zip_sha256="8" * 64),
            lambda value: value["provenance"].update(arm_artifact_sha256={}),
            lambda value: value["provenance"].update(strict_assembly="INCONCLUSIVE"),
        )
        for index, corrupt in enumerate(hazards):
            with self.subTest(hazard=index):
                value = audit_fixture()
                corrupt(value)
                with self.assertRaises(reporter.ReportError):
                    reporter.validate_audit(value)

    def test_rejects_duplicate_keys_and_nonfinite_json_before_creating_output(self):
        malformed = ('{"status":"VERIFIED","status":"VERIFIED"}', '{"value":1e999}', '{"value":NaN}')
        with tempfile.TemporaryDirectory() as temporary:
            audit_path = Path(temporary) / "audit.json"
            output = Path(temporary) / "export"
            for payload in malformed:
                with self.subTest(payload=payload):
                    audit_path.write_text(payload, encoding="utf-8")
                    self.assertEqual(reporter.main(["--audit", str(audit_path), "--output", str(output)]), 1)
                    self.assertFalse(output.exists())
