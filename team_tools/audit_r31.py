"""Verify the R30/R31 paired logs at the benchmark checkout. AI-assisted."""
import argparse
import json
import math
from pathlib import Path

from team_tools import run_r31_comparison as run
from team_tools.audit_r26_pair import read, check, digest, series, compare
from team_tools.audit_r30 import sensitivity


def audit(stage):
    report = read(stage/"comparison.json")
    progress = read(stage/"progress.json")
    frozen = run.core.FrozenInputs.capture(True)
    check(report["source_sha"] == progress["source_sha"] == frozen.sha, "wrong source")
    check(progress["status"] == report["status"] == "VERIFIED_FULL_SUITE_ASSEMBLY", "incomplete")
    check(progress["retries"] == 0 and progress["timeout_s"] == run.engine.TIMEOUT
          and progress["budget_s"] == run.engine.BUDGET
          and 1 <= progress["concurrent"] == report["concurrent_limit"] <= 4
          and 0 < report["wall_s"] <= run.engine.BUDGET, "budget mismatch")
    verified = run.verify(stage, frozen, progress["pins"])
    check(all(report[k] == v for k, v in verified.items()), "altered comparison")
    old_dir = run.core.rb.REPO_ROOT / "team/research/nmindui_20261209"
    old = read(old_dir/"R30_COMPARISON.json")
    check(digest(old_dir/"R30_COMPARISON.json") == read(old_dir/"R30_PHASES.json")["comparison_sha256"],
          "previous comparison hash")
    cases = {}
    for s in run.core.ROSTER:
        rows = report["metrics"][s]
        previous = old["metrics"][s][run.R30]["experiment_id"]
        current = rows[run.R30]["experiment_id"]
        check(old["pins"][previous]["measured_components_sha256"] ==
              report["pins"][current]["measured_components_sha256"], "R30 reward drift")
        arms, hashes = {}, {}
        for j in run.jobs(stage):
            if j.scenario == s:
                check(rows[j.policy]["diagnostics"]["occupancy_guarded_steps"] == 0, "fallback")
                arms[j.policy], hashes[j.policy] = series(j.summary, rows[j.policy])
        base, test = arms[run.R30], arms[run.R31]
        periods = compare(base, test)
        daily = sensitivity(base, test)
        check(abs(math.fsum(v["loss"] for v in periods.values()) + daily["all_gain"]) < 1e-6,
              "period sum differs from daily sum")
        cases[s] = dict(periods=periods, days=daily, ahu_sha_at_analysis=hashes)
    frozen.verify()
    for j in run.jobs(stage):
        check(run.core._artifact_pins(j) == report["pins"][j.directory.name], "artifact drift")
    return dict(status="VERIFIED_PHASE_LOGS", source=frozen.sha,
                comparison_sha256=digest(stage/"comparison.json"), cases=cases,
                scope="periods = R31 minus R30 cumulative; days gain = R30 minus R31 cumulative")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with run.configured():
        result = audit(args.stage.resolve())
    payload = json.dumps(result, indent=2, allow_nan=False)
    with args.output.open("x", encoding="utf8", newline="\n") as f:
        f.write(payload + "\n")
    print(result["status"])
