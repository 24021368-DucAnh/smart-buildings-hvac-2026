"""Run the fixed R04/R09 adaptive empty-day confirmation comparison through B02."""

from __future__ import annotations

from contextlib import contextmanager
from functools import partial

from team_tools import run_nmindui_pressure as core


BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_empty_confirm_r09"
POLICIES = (BASELINE, CANDIDATE)
HELPER = "team.evaluate_nmindui_r09"
BOOTSTRAP = core.rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')",
)
EXTRA_SOURCE = ("team/evaluate_nmindui_r09.py", "team_tools/run_nmindui_r09.py")


def _report(core_report, driver, complete, selected, assembled):
    report = core_report(driver, complete, selected, assembled)
    if report["gates"] is not None:
        report["gates"]["activation"] = any(
            row["candidate"]["diagnostics"].get("trimmed_plans", 0) > 0
            for row in report["rows"]
        )
        early_steps = (
            row["candidate"]["diagnostics"].get("empty_early_confirm_steps", 0)
            for row in report["rows"]
        )
        report["gates"]["empty_confirm_activation"] = any(
            type(count) is int and count > 0 for count in early_steps
        )
        report["activation_observed"] = (
            report["gates"]["activation"] and report["gates"]["empty_confirm_activation"]
        )
        report["status"] = "ELIGIBLE_FOR_REVIEW" if all(report["gates"].values()) else "KEEP_R04"
    elif report["status"] == "KEEP_R01":
        report["status"] = "KEEP_R04"
    return report


@contextmanager
def configured_core():
    """Scope R09 policy names, producer pins and report handling to one CLI call."""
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
