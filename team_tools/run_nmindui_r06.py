"""Fixed R04/R06 comparison; no runtime experiment is started on import."""
from contextlib import contextmanager
from functools import partial
import math
from team_tools import run_nmindui_r05 as previous

core = previous.core
BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_component_guard_r06"
POLICIES = (BASELINE, CANDIDATE)
HELPER = "team.evaluate_nmindui_r06"
BOOTSTRAP = previous.BOOTSTRAP.replace(previous.HELPER, HELPER)
EXTRA_SOURCE = ("team/evaluate_nmindui_r06.py", "team_tools/run_nmindui_r06.py",
                "team_tools/run_nmindui_r05.py")
INCREASE_KEYS = ("r06_max_fan_increase", "r06_max_chiller_increase",
                 "r06_max_zone_coil_increase", "r06_max_zone_miss_increase")
COUNT_KEYS = ("rank_evaluations", "rank_changed", "off_to_on", "r06_accepted",
              "r06_unrestricted_changes", "r06_rejected_proposals", "r06_off_kept",
              "r06_eligible_alternatives")
GATE_KEYS = frozenset(("relative_mean_loss_reduction", "per_case_total_loss_regression",
                       "per_case_comfort_regression", "activation", "source_and_input_provenance",
                       "rank_change_activation", "component_guard"))


def valid_guard(diagnostics):
    if any(type(diagnostics.get(k)) is not int or diagnostics[k] < 0 for k in COUNT_KEYS):
        return False
    if any(type(diagnostics.get(k)) not in (int, float)
           or not math.isfinite(diagnostics[k]) or diagnostics[k] != 0 for k in INCREASE_KEYS):
        return False
    d = diagnostics
    return (d["off_to_on"] == 0 and d["rank_changed"] == d["r06_accepted"]
            and d["rank_changed"] <= d["rank_evaluations"]
            and d["r06_rejected_proposals"] <= d["r06_unrestricted_changes"] <= d["rank_evaluations"]
            and d["r06_off_kept"] <= d["rank_evaluations"])


def _report(report_function, driver, complete, selected, assembled):
    report = report_function(driver, complete, selected, assembled)
    if report["gates"] is not None:
        rows = report["rows"]
        report["gates"]["component_guard"] = bool(rows) and all(
            valid_guard(row["candidate"]["diagnostics"]) for row in rows)
        report["status"] = "ELIGIBLE_FOR_REVIEW" if all(report["gates"].values()) else "KEEP_R04"
    return report


@contextmanager
def configured_core():
    with previous.configured_core():
        settings = dict(BASELINE=BASELINE, CANDIDATE=CANDIDATE, POLICIES=POLICIES,
                        HELPER=HELPER, BOOTSTRAP=BOOTSTRAP,
                        EXTRA_SOURCE=core.EXTRA_SOURCE+EXTRA_SOURCE,
                        _report=partial(_report, core._report), __doc__=__doc__)
        old = {k: getattr(core, k) for k in settings}
        try:
            vars(core).update(settings)
            yield
        finally:
            vars(core).update(old)


def main(argv=None):
    with configured_core():
        return core.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
