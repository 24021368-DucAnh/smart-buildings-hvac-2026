"""Run the fixed R04/R21 conservative-preheat comparison through B02."""

from __future__ import annotations

from contextlib import contextmanager
from functools import partial

from team_tools import run_nmindui_pressure as core


BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_conservative_preheat_r21"
POLICIES = (BASELINE, CANDIDATE)
HELPER = "team.evaluate_nmindui_r21"
BOOTSTRAP = core.rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')",
)
EXTRA_SOURCE = ("team/evaluate_nmindui_r21.py", "team_tools/run_nmindui_r21.py")


def _report(core_report, driver, complete, selected, assembled):
    report = core_report(driver, complete, selected, assembled)
    if report["gates"] is not None:
        preheat_changes = (row["candidate"]["diagnostics"].get("preheat_model_steps", 0) for row in report["rows"])
        report["gates"]["conservative_preheat_activation"] = any(
            type(count) is int and count > 0 for count in preheat_changes
        )
        report["status"] = "ELIGIBLE_FOR_REVIEW" if all(report["gates"].values()) else "KEEP_R04"
    elif report["status"] == "KEEP_R01":
        report["status"] = "KEEP_R04"
    return report


@contextmanager
def configured_core():
    """Scope R21 policy names, producer pins and report handling to one CLI call."""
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
