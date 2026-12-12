"""Audit five R30 arms per climate with day and phase sensitivity. AI-assisted."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from team_tools import run_r30_comparison as run
from team_tools.audit_r26_pair import read, digest, check, series
from team_tools.audit_r27_phases import phase_contrast, afternoon, peak_risk


def sensitivity(base, candidate):
    check(base.keys() == candidate.keys(), "misaligned days")
    daily = defaultdict(list)
    for ts in base:
        daily[ts.date()].append(base[ts][1]["loss"] - candidate[ts][1]["loss"])
    total = math.fsum(math.fsum(v) for v in daily.values())
    full = [math.fsum(v) for v in daily.values() if len(v) == 288]
    check(len(full) >= 2, "too few complete days")
    return dict(all_gain=total, full_days=len(full), complete_gain=math.fsum(full),
                complete_without_best=math.fsum(full)-max(full),
                wins=sum(x > 0 for x in full), losses=sum(x < 0 for x in full))


def audit(stage):
    core = run.core
    progress = read(stage/"progress.json")
    report = read(stage/"comparison.json")
    frozen = core.FrozenInputs.capture(True)
    check(progress["status"] == report["status"] == "VERIFIED_FULL_SUITE_ASSEMBLY",
          "incomplete comparison")
    check(progress["source_sha"] == report["source_sha"] == frozen.sha, "wrong checkout")
    check(progress["retries"] == 0 and progress["concurrent"] == report["concurrent_limit"]
          and 1 <= progress["concurrent"] <= 4 and progress["wall_s"] <= run.engine.BUDGET,
          "resource protocol mismatch")
    rebuilt = run.verify(stage, frozen, progress["pins"])
    check(all(report[k] == v for k, v in rebuilt.items()), "report changed")
    old = read(core.rb.REPO_ROOT / "team/research/nmindui_20261209/R27_COMPARISON.json")
    cases = {}
    for case in core.ROSTER:
        config = (core.rb.DEFAULT_SCENARIOS/case/"config.gin").read_text(encoding="utf8").splitlines()
        check("evening_start_hour = 19" in config and "time_step_sec = 300" in config,
              "phase definition is specific to current schedule")
        arms, evidence, days = {}, {}, {}
        for job in run.jobs(stage):
            if job.scenario != case:
                continue
            p = job.policy
            pin = report["pins"][job.directory.name]["measured_components_sha256"]
            if p in (run.R04, run.R20):
                prior = old["metrics"][case][p]["experiment_id"]
                check(pin == old["pins"][prior]["measured_components_sha256"], "baseline reward drift")
            arm, ahu_sha = series(job.summary, report["metrics"][case][p])
            arms[p] = arm
            path = job.summary.with_name("timeseries.csv")
            days[p] = afternoon(path, arm)
            evidence[p] = dict(ahu=ahu_sha, temperatures=digest(path))
        contrasts = {}
        for p in run.POLICIES[:-1]:
            phase = phase_contrast(arms[p], arms[run.R30])
            summary = sensitivity(arms[p], arms[run.R30])
            check(abs(summary["all_gain"] + math.fsum(v["loss"] for v in phase["delta"].values()))
                  < 1e-6, "phase mismatch")
            contrasts[p] = dict(sensitivity=summary,
                                phases={k: v["loss"] for k, v in phase["delta"].items()},
                                afternoon=peak_risk(days[p], days[run.R30]))
        cases[case] = dict(hashes_at_analysis=evidence, contrasts=contrasts)
    frozen.verify()
    for job in run.jobs(stage):
        check(core._artifact_pins(job) == progress["pins"][job.directory.name], "artifacts changed")
    return dict(status="VERIFIED_PHASE_LOGS", source=frozen.sha,
                comparison_sha256=digest(stage/"comparison.json"), cases=cases,
                scope="Sensitivity gain = baseline minus R30 cumulative loss; phases and "
                      "afternoon deltas = R30 minus baseline. AHU and temperature hashes at analysis.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with run.configured():
        result = audit(args.stage.resolve())
    payload = json.dumps(result, indent=2, allow_nan=False)
    with args.output.open("x", encoding="utf8") as f:
        f.write(payload + "\n")
    print(result["status"])
