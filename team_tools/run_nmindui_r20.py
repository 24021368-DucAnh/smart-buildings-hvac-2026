"""Run R04/R20 by default, R20/R25 with --assignment or R20/R27 with --storage, through B02."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from functools import partial

from team_tools import run_nmindui_pressure as core


BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_earned_margin_r20"
POLICIES = (BASELINE, CANDIDATE)
HELPER = "team.evaluate_nmindui_r20"
BOOTSTRAP = core.rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')",
)
EXTRA_SOURCE = ("team/evaluate_nmindui_r20.py", "team_tools/run_nmindui_r20.py")


def _report(core_report, driver, complete, selected, assembled):
    report = core_report(driver, complete, selected, assembled)
    counter = {"team3_departure_assignment_r25": "assignment_releases",
               "team3_storage_reachability_r27": "storage_steps"}.get(core.CANDIDATE)
    keep = "KEEP_R20" if counter else "KEEP_R04"
    if counter:
        report["activation_observed"] = any(
            row["candidate"]["diagnostics"][counter] > 0 for row in report["rows"]
        )
    if report["gates"] is not None:
        if counter:
            report["gates"]["activation"] = report["activation_observed"]
        relax_changes = (row["candidate"]["diagnostics"].get("margin_relax_steps", 0) for row in report["rows"])
        report["gates"]["earned_margin_activation"] = any(
            type(count) is int and count > 0 for count in relax_changes
        )
        report["status"] = "ELIGIBLE_FOR_REVIEW" if all(report["gates"].values()) else keep
    elif report["status"] == "KEEP_R01":
        report["status"] = keep
    return report


@contextmanager
def configured_core(*, assignment=False, storage=False):
    """Scope R20 policy names, producer pins and report handling to one CLI call."""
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
    if assignment or storage:
        pair = (CANDIDATE, "team3_storage_reachability_r27" if storage else "team3_departure_assignment_r25")
        settings.update(BASELINE=pair[0], CANDIDATE=pair[1], POLICIES=pair)
    previous = {name: getattr(core, name) for name in settings}
    try:
        vars(core).update(settings)
        yield
    finally:
        vars(core).update(previous)


def main(argv=None):
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--assignment", action="store_true")
    group.add_argument("--storage", action="store_true")
    options, args = parser.parse_known_args(argv)
    with configured_core(assignment=options.assignment, storage=options.storage):
        return core.main(args)


if __name__ == "__main__":
    raise SystemExit(main())
