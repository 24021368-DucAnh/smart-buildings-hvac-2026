"""R28 two-case development screen. AI-assisted. No simulator calls."""
import argparse
import json
from pathlib import Path

from team_tools import run_nmindui_r28 as runner
from team_tools.audit_r26_pair import check, read, series, digest
from team_tools.audit_r27_phases import phase_contrast, afternoon, peak_risk

core = runner.core


def screen(rows):
    check([r["scenario"] for r in rows] == list(core.ROSTER[1:3]), "wrong scenario roster")
    before = sum(r["baseline"]["loss"] for r in rows)
    after = sum(r["candidate"]["loss"] for r in rows)
    gain = (before-after)/before
    gates = dict(mean_gain=gain >= .001,
                 loss=all(r["delta_loss"] <= 1e-7 for r in rows),
                 comfort=all(r["delta_weighted_comfort_loss"] <= 1e-6 for r in rows),
                 activation=all(r["candidate"]["diagnostics"]["protected_zone_steps"] > 0
                                for r in rows),
                 no_guards=all(r[k]["diagnostics"]["occupancy_guarded_steps"] == 0
                               for r in rows for k in ("baseline", "candidate")))
    return dict(mean_r27=before/2, mean_r28=after/2, relative_gain=gain, gates=gates,
                decision="REVIEW_ONLY" if all(gates.values()) else "STOP_R28")


def audit(stages):
    check(len(stages) == 2, "two stages required")
    frozen = core.FrozenInputs.capture(True)
    previous = read(core.rb.REPO_ROOT/"team/research/nmindui_20261209/R27_COMPARISON.json")
    rows, details = [], {}
    for stage, case in zip(stages, core.ROSTER[1:3]):
        report = read(stage/"report.json")
        driver = read(stage/"driver.json")
        index = read(stage/"index.json")
        check(driver["source_sha"] == report["source_sha"] == frozen.sha, "wrong source")
        check(driver["status"] == report["driver_status"] == "SUCCEEDED_FULL_PAIR", "incomplete")
        check(len(index["attempts"]) == 2 and driver["workers"] == 1 and driver["retries"] == 0
              and driver["max_wall_seconds"] == 3600 and driver["timeout_seconds"] == 1800
              and report["steps"] == driver["steps"] == 8640, "protocol mismatch")
        complete, evidence, arms, days = {}, {}, [], []
        for i, (entry, policy) in enumerate(zip(index["attempts"], runner.POLICIES), 1):
            name = f"{stage.name}-{i:03}"
            check((entry["id"], entry["scenario"], entry["policy"], entry["status"],
                   entry["exit_code"]) == (name, case, policy, "VERIFIED", 0), "wrong membership")
            job = core.Job(stage/name, case, policy, 8640)
            pins = {k: entry[k] for k in core._artifact_pins(job)}
            _, metrics = core._verified_arm(job, frozen, previous=pins)
            if i == 1:
                old = previous["metrics"][case][policy]["experiment_id"]
                check(previous["pins"][old]["measured_components_sha256"] ==
                      pins["measured_components_sha256"], "R27 reward mismatch")
            complete[case, policy] = metrics
            arm, sha = series(job.summary, metrics)
            path = job.summary.with_name("timeseries.csv")
            days.append(afternoon(path, arm))
            arms.append(arm)
            evidence[policy] = dict(pins=pins, ahu_hash_at_analysis=sha,
                                    timeseries_hash_at_analysis=digest(path))
            check(core._artifact_pins(job) == pins, "artifacts changed")
        check(report["rows"] == core._pair_rows(complete, [case]), "metric mismatch")
        rows.extend(report["rows"])
        details[case] = dict(evidence=evidence, phase=phase_contrast(*arms),
                             peak=peak_risk(*days), wall_s=driver["runtime_wall_s"],
                             report_sha256=digest(stage/"report.json"))
    frozen.verify()
    return dict(status="VERIFIED_TWO_DEV_PAIRS", source_sha=frozen.sha,
                rows=rows, details=details, **screen(rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("denver", type=Path)
    parser.add_argument("phoenix", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with runner.configured_core():
        result = audit([args.denver.resolve(), args.phoenix.resolve()])
    payload = json.dumps(result, indent=2, allow_nan=False)
    with args.output.open("x", encoding="utf8") as f:
        f.write(payload+"\n")
    print(result["decision"], result["relative_gain"], result["gates"])
