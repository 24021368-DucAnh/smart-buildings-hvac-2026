"""Check R05 wiring and report labels without evaluating a controller."""

import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from team import evaluate_nmindui_r05 as evaluator
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.rank_trim import Team3PostTrimRankingPolicy
from team_tools import run_nmindui_pressure as core
from team_tools import run_nmindui_r05 as r05


BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_post_trim_rank_r05"
CONFIGURED_NAMES = (
    "BASELINE", "CANDIDATE", "POLICIES", "HELPER", "BOOTSTRAP", "EXTRA_SOURCE",
    "_report", "__doc__",
)


class R05WorkflowTests(unittest.TestCase):
    def test_cli_delegates_with_exact_policies_helper_and_extra_source_pins(self):
        original_pins = core.EXTRA_SOURCE
        argv = ["--steps", "8640", "--experiment-prefix", "r05-fixture"]

        def inspect_launch(passed):
            self.assertEqual(passed, argv)
            self.assertEqual(core.BASELINE, BASELINE)
            self.assertEqual(core.CANDIDATE, CANDIDATE)
            self.assertEqual(core.POLICIES, (BASELINE, CANDIDATE))
            self.assertEqual(core.HELPER, "team.evaluate_nmindui_r05")
            self.assertIn("runpy.run_module('team.evaluate_nmindui_r05', run_name='__main__')",
                          core.BOOTSTRAP)
            self.assertEqual(core.EXTRA_SOURCE, original_pins + (
                "team/evaluate_nmindui_r05.py", "team_tools/run_nmindui_r05.py",
            ))
            return 17

        with patch.object(core, "main", side_effect=inspect_launch):
            self.assertEqual(r05.main(argv), 17)
        self.assertIs(core.EXTRA_SOURCE, original_pins)
        self.assertEqual(core.HELPER, "team.evaluate_nmindui")

    def test_configuration_is_restored_on_an_exception(self):
        prior = {name: getattr(core, name) for name in CONFIGURED_NAMES}
        with patch.object(core, "main", side_effect=RuntimeError("interrupted launch")):
            with self.assertRaisesRegex(RuntimeError, "interrupted launch"):
                r05.main([])
        for name, value in prior.items():
            self.assertIs(getattr(core, name), value, name)

    def test_full_report_keeps_core_thresholds(self):
        for loss, decision in ((0.998, "ELIGIBLE_FOR_REVIEW"), (0.9995, "KEEP_R04")):
            with self.subTest(loss=loss), r05.configured_core():
                report = core._report(self.make_driver("SUCCEEDED_FULL"), self.make_cases(loss),
                                      core.ROSTER, {"policies": {
                                          BASELINE: {"mean_loss": 1.0},
                                          CANDIDATE: {"mean_loss": loss},
                                      }})
                self.assertEqual(report["status"], decision)
                self.assertEqual(len(report["rows"]), 5)
                self.assertEqual(report["mean_loss"], {BASELINE: 1.0, CANDIDATE: loss})
                self.assertEqual(report["gates"]["relative_mean_loss_reduction"],
                                 decision == "ELIGIBLE_FOR_REVIEW")

    def test_unchanged_r05_ranking_keeps_r04_despite_a_lower_mean(self):
        with r05.configured_core():
            report = core._report(self.make_driver("SUCCEEDED_FULL"),
                                  self.make_cases(0.998, candidate_rank_changed=0), core.ROSTER,
                                  {"policies": {
                                      BASELINE: {"mean_loss": 1.0}, CANDIDATE: {"mean_loss": 0.998},
                                  }})
        self.assertTrue(report["gates"]["activation"])
        self.assertFalse(report["gates"]["rank_change_activation"])
        self.assertEqual(report["status"], "KEEP_R04")

    def test_partial_report_has_no_mean(self):
        scenario = core.ROSTER[0]
        complete = {key: row for key, row in self.make_cases(0.99).items() if key[0] == scenario}
        with r05.configured_core():
            report = core._report(self.make_driver("INCOMPLETE_BUDGET"), complete, core.ROSTER, None)
        self.assertEqual(report["status"], "INCONCLUSIVE")
        self.assertEqual(len(report["rows"]), 1)
        self.assertIsNone(report["mean_loss"])

    def test_guard_rejection_keeps_r04_and_preserves_guard_evidence(self):
        guard = {"scenario": core.ROSTER[0], "policy": CANDIDATE, "guarded_steps": 1}
        driver = {**self.make_driver("FAILED_GUARD"), "observed_guard": guard}
        with r05.configured_core():
            report = core._report(driver, {}, core.ROSTER, None)
        self.assertEqual(report["status"], "KEEP_R04")
        self.assertEqual(report["observed_guard"], guard)
        self.assertIsNone(report["mean_loss"])

    def test_evaluator_uses_the_requested_subclasses(self):
        self.assertEqual(tuple(evaluator.POLICY_MAP), (BASELINE, CANDIDATE))
        self.assertTrue(issubclass(evaluator.POLICY_MAP[BASELINE], Team3FlowPreservingPressurePolicy))
        self.assertTrue(issubclass(evaluator.POLICY_MAP[CANDIDATE], Team3PostTrimRankingPolicy))

    def test_evaluator_binds_r05_diagnostics_to_producer_summary(self):
        instance = SimpleNamespace(name=CANDIDATE, k=288,
                                   experiment_diagnostics=lambda: {"rank_changed": 3})
        prior_helper = evaluator.diagnostics.HELPER
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            path = directory / "diagnostics.json"
            summary = directory / "results" / "fixture_building" / "fixture_weather" / CANDIDATE / "summary.json"
            summary.parent.mkdir(parents=True)
            summary.write_text(json.dumps({"policy": CANDIDATE}), encoding="utf-8")
            with patch.object(evaluator.diagnostics, "_instances", [instance]):
                evaluator._write_diagnostics(path)
            data = path.read_bytes()
            self.assertEqual(json.loads(data), {
                "schema_version": 1, "helper": "team.evaluate_nmindui_r05",
                "instances": [{"policy": CANDIDATE, "action_steps": 288,
                               "counters": {"rank_changed": 3, "occupancy_guarded_steps": 0}}],
            })
            self.assertEqual(json.loads(summary.read_bytes())["diagnostic_sha256"],
                             hashlib.sha256(data).hexdigest())
        self.assertEqual(evaluator.diagnostics.HELPER, prior_helper)

    @staticmethod
    def make_driver(status):
        return {
            "status": status, "failure": None, "steps": 8640, "source_sha": "a" * 40,
            "contract_reset_precondition": {"status": "REQUIRES_SOURCE_BOUND_REVIEW"},
        }

    @staticmethod
    def make_cases(candidate_loss, candidate_rank_changed=1):
        return {
            (scenario, policy): {
                "loss": loss, "weighted_comfort_loss": 0.75, "weighted_cost_loss": 0.125,
                "weighted_carbon_loss": 0.125, "diagnostics": {
                    "trimmed_plans": 1, "rank_changed": candidate_rank_changed if policy == CANDIDATE else 0,
                },
            }
            for scenario in core.ROSTER for policy, loss in ((BASELINE, 1.0), (CANDIDATE, candidate_loss))
        }


if __name__ == "__main__":
    unittest.main()
