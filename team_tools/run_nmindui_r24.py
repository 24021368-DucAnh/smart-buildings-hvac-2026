"""Run R04/R24, R20/R26 (--recovery), or R26/R29C (--capacity) through B02."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
from functools import partial

from team_tools import run_nmindui_pressure as core


BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_deadline_start_r24"
POLICIES = (BASELINE, CANDIDATE)
HELPER = "team.evaluate_nmindui_r24"
BOOTSTRAP = core.rb.EVALUATOR_BOOTSTRAP.replace(
    "runpy.run_module('smart_buildings.evaluate', run_name='__main__')",
    f"runpy.run_module('{HELPER}', run_name='__main__')",
)
EXTRA_SOURCE = ("team/evaluate_nmindui_r24.py", "team_tools/run_nmindui_r24.py")


def _report(core_report, driver, complete, selected, assembled):
    report = core_report(driver, complete, selected, assembled)
    keep, counter = {
        CANDIDATE: ("KEEP_R04", "startup_deferred_ahu_steps"),
        "team3_recovery_mpc_r26": ("KEEP_R20", "recovery_changes"),
        "team3_capacity_envelope_r29c": ("KEEP_R26C", "capacity_calls"),
    }[core.CANDIDATE]
    report["activation_observed"] = any(
        row["candidate"]["diagnostics"].get(counter, 0) > 0
        for row in report["rows"]
    )
    if report["gates"] is not None:
        report["gates"]["activation"] = report["activation_observed"]
        report["status"] = "ELIGIBLE_FOR_REVIEW" if all(report["gates"].values()) else keep
    elif report["status"] == "KEEP_R01":
        report["status"] = keep
    return report


@contextmanager
def configured_core(*, recovery=False, capacity=False):
    """Scope R24 policy names, producer pins and report handling to one CLI call."""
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
    if recovery or capacity:
        pair = (("team3_recovery_mpc_r26", "team3_capacity_envelope_r29c") if capacity
                else ("team3_earned_margin_r20", "team3_recovery_mpc_r26"))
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
    group.add_argument("--recovery", action="store_true")
    group.add_argument("--capacity", action="store_true")
    options, args = parser.parse_known_args(argv)
    with configured_core(recovery=options.recovery, capacity=options.capacity):
        return core.main(args)


if __name__ == "__main__":
    raise SystemExit(main())
