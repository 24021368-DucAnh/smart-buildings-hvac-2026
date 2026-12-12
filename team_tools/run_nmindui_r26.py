"""Run the fixed R04/R26 deadline start comparison through B02."""

from __future__ import annotations

from contextlib import contextmanager
from functools import partial

from team_tools import run_nmindui_pressure as core


BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_opening_feedback_r26"
POLICIES = (BASELINE, CANDIDATE)
HELPER = "team.evaluate_nmindui_r26"
BOOTSTRAP = core.rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')",
)
EXTRA_SOURCE = ("team/evaluate_nmindui_r26.py", "team_tools/run_nmindui_r26.py")


def _report(core_report, driver, complete, selected, assembled):
    report = core_report(driver, complete, selected, assembled)
    report["activation_observed"] = any(
        row["candidate"]["diagnostics"].get("startup_deferred_ahu_steps", 0) > 0
        for row in report["rows"]
    )
    report["feedback_observed"] = any(
        row["candidate"]["diagnostics"].get("feedback_vetoes", 0) > 0
        for row in report["rows"]
    )
    if report["gates"] is not None:
        report["gates"]["feedback"] = report["feedback_observed"]
        report["gates"]["activation"] = report["activation_observed"]
        report["status"] = "ELIGIBLE_FOR_REVIEW" if all(report["gates"].values()) else "KEEP_R04"
    elif report["status"] == "KEEP_R01":
        report["status"] = "KEEP_R04"
    return report


@contextmanager
def configured_core():
    """Scope R26 policy names, producer pins and report handling to one CLI call."""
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
