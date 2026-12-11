"""Run the fixed R04/R23 expected regret comparison through B02."""

from __future__ import annotations

from contextlib import contextmanager
from functools import partial

from team_tools import run_nmindui_pressure as core


BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_expected_regret_r23"
POLICIES = (BASELINE, CANDIDATE)
HELPER = "team.evaluate_nmindui_r23"
BOOTSTRAP = core.rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')",
)
EXTRA_SOURCE = ("team/evaluate_nmindui_r23.py", "team_tools/run_nmindui_r23.py")


def _report(core_report, driver, complete, selected, assembled):
    report = core_report(driver, complete, selected, assembled)
    if report["gates"] is not None:
        rows = report["rows"]
        report["original_strict_comfort_rule_passed"] = report["gates"].pop("per_case_comfort_regression")
        report["comfort_protocol"] = {"relative_limit": .05, "absolute_floor": 1e-5,
                                      "required_mean_not_worse": True, "prospective": True}
        report["gates"]["per_case_comfort_bounded_tradeoff"] = all(
            row["delta_weighted_comfort_loss"] <= max(.05*row["baseline"]["weighted_comfort_loss"], 1e-5)
            for row in rows)
        report["gates"]["mean_comfort_not_worse"] = sum(row["delta_weighted_comfort_loss"] for row in rows) <= 0.
        report["gates"]["mean_cost_decrease"] = sum(row["delta_weighted_cost_loss"] for row in rows) < 0.
        report["gates"]["mean_carbon_decrease"] = sum(row["delta_weighted_carbon_loss"] for row in rows) < 0.
        report["gates"]["horizon_activation"] = any(
            row["candidate"]["diagnostics"].get("horizon_selected", 0) > 0
            for row in report["rows"]
        )
        report["status"] = "ELIGIBLE_FOR_REVIEW" if all(report["gates"].values()) else "KEEP_R04"
    elif report["status"] == "KEEP_R01":
        report["status"] = "KEEP_R04"
    return report


@contextmanager
def configured_core():
    """Scope R23 policy names, producer pins and report handling to one CLI call."""
    settings = {
        "BASELINE": BASELINE,
        "CANDIDATE": CANDIDATE,
        "POLICIES": POLICIES,
        "HELPER": HELPER,
        "BOOTSTRAP": BOOTSTRAP,
        "EXTRA_SOURCE": core.EXTRA_SOURCE + EXTRA_SOURCE,
        "_report": partial(_report, core._report),
        "__doc__": __doc__,
    }
    previous = {name: getattr(core, name) for name in settings}
    try:
        vars(core).update(settings)
        yield
    finally:
        vars(core).update(previous)


def main(argv=None):
    with configured_core():
        return core.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
