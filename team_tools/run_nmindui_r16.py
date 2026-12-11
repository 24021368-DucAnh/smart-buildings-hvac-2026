"""Run the fixed R15/R16 economic-water comparison through B02."""

from __future__ import annotations

from contextlib import contextmanager
from functools import partial

from team_tools import run_nmindui_pressure as core


BASELINE = "team3_recovered_pulse_r15"
CANDIDATE = "team3_recovered_economic_water_r16"
POLICIES = (BASELINE, CANDIDATE)
HELPER = "team.evaluate_nmindui_r16"
BOOTSTRAP = core.rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')",
)
EXTRA_SOURCE = ("team/evaluate_nmindui_r16.py", "team_tools/run_nmindui_r16.py")


def _report(core_report, driver, complete, selected, assembled):
    report = core_report(driver, complete, selected, assembled)
    if report["gates"] is not None:
        water_changes = (row["candidate"]["diagnostics"].get("economic_water_changed_steps", 0) for row in report["rows"])
        report["gates"]["economic_water_activation"] = any(
            type(count) is int and count > 0 for count in water_changes
        )
        report["status"] = "ELIGIBLE_FOR_REVIEW" if all(report["gates"].values()) else "KEEP_R15"
    elif report["status"] == "KEEP_R01":
        report["status"] = "KEEP_R15"
    return report


@contextmanager
def configured_core():
    """Scope R16 policy names, producer pins and report handling to one CLI call."""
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
