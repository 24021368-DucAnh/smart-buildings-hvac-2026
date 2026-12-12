"""Read locally bound R28 diagnostic traces. No simulation. Team 3, AI-assisted."""
import argparse
from datetime import datetime, timedelta
import json
from pathlib import Path

import numpy as np

from team_tools import run_r28_trace as runner
from team_tools.audit_r26_pair import read, digest, records, check

core = runner.core


def align(seen, sensor):
    """Test a one-tick lag and match columns by temperature, never by index."""
    check(seen.shape == sensor.shape, "zone sensor dimensions")
    # Use distributed samples to identify a permutation, then check all rows.
    stamps = np.linspace(0, len(sensor)-2, min(96, len(sensor)-1), dtype=int)
    distance = np.max(abs(seen[stamps+1, :, None] - sensor[stamps, None, :]), axis=0)
    mapping = np.argmin(distance, axis=1)
    check(len(set(mapping)) == len(mapping), "ambiguous sensor mapping")
    error = np.max(abs(seen[1:] - sensor[:-1, mapping]))
    check(error < 0.001, "cannot align measured temperatures")
    return mapping, float(error)


def event(z, i, a):
    # Observer innovations for the departure ledger precede this decision.
    frame = dict(tick=int(i), observed_hour=float(z["hour"][i]),
                 count=int(z["count"][i]), peak=int(z["peak"][i]),
                 capacity=int(z["capacity"][i]), released=bool(z["released"][i, a]),
                 departures=int(z["departures"][i, a]), ahu_on=int(z["action"][i, z["zone_ahu"][a]]),
                 pump_on=int(z["action"][i, -1]))
    for name in ("seen", "estimate", "low", "high", "innovation", "sensitivity", "heat",
                 "conductance", "supply", "noise", "mass", "load"):
        x = z[name][i, a]
        frame[name] = float(x) if np.isfinite(x) else None
    return frame


def load_arm(job, frozen, pins, old):
    _, metrics = core._verified_arm(job, frozen, previous=pins)
    pin = runner.check_trace(job, metrics)
    case, policy = job.scenario, job.policy
    original = old["metrics"][case][policy]
    old_pins = old["pins"][original["experiment_id"]]
    check(old_pins["measured_components_sha256"] == pins["measured_components_sha256"],
          "reward CSV differs from original")
    check(metrics["loss"] == original["loss"] and metrics["weighted_comfort_loss"] ==
          original["weighted_comfort_loss"], "summary differs from original")
    times = list(records(job.summary.with_name("timeseries.csv")))
    dates = [datetime.fromisoformat(t["timestamp"]) - timedelta(minutes=5) for t in times]
    data = job.diagnostic.with_name("trace.npz")
    with np.load(data, allow_pickle=False) as archive:
        z = {k: archive[k] for k in archive.files}
    check(digest(data) == pin, "trace changed")
    sensor = np.array([[float(r[f"zone_{j}_temp"]) for j in range(z["seen"].shape[1])]
                       for r in times])
    check(len(dates) == job.steps == len(z["seen"]), "trace length")
    check(all(abs((dt.hour+dt.minute/60)-h) < .001 or abs((dt.hour+dt.minute/60)-h) > 23.999
              for dt, h in zip(dates, z["hour"])), "clock mismatch")
    mapping, err = align(z["seen"], sensor)
    receipt = dict(pin=pin, max_sensor_error_K=err, steps=job.steps,
                   action_mismatches=metrics["diagnostics"]["trace_action_mismatch"],
                   reward_csv_sha256=pins["measured_components_sha256"],
                   runtime_wall_s=metrics["runtime_wall_s"], process_cpu_s=metrics["process_cpu_s"])
    return dates, z, mapping, receipt


def scores(z, t):
    """Reconstruct the inherited headcount-normalized innovation at t."""
    raw = -z["innovation"][t] / (z['person_w'] * z['sensitivity'][t])
    residual = raw - np.median(raw)
    for g in np.unique(z['zone_ahu']):
        mask = z['zone_ahu'] == g
        if mask.sum() >= 4:
            residual[mask] = raw[mask] - np.median(raw[mask])
    return residual / z['signature'][t]


def shadow(z):
    """Historical sensitivity only. Does not generate counterfactual temperatures."""
    edges = z['released'][1:] & ~z['released'][:-1]
    counts = dict(releases=int(edges.sum()), flagged=0, historical_ticks=0, cold_ticks=0)
    for t, a in zip(*np.where(edges)):
        t += 1
        if t < 6:
            continue
        background = np.median([abs(scores(z, k)[a]) for k in range(t-4, t)])
        if scores(z, t)[a] - background <= .45:
            counts["flagged"] += 1
            end = t
            while end < len(edges)+1 and z["released"][end, a] and z["now"][end]:
                end += 1
            counts["historical_ticks"] += int(end-t)
            counts["cold_ticks"] += int(np.sum(z["seen"][t:end, a] < 292))
    return counts


def describe(job, dates, z, mapping):
    denver = job.scenario == core.ROSTER[1]
    field = 66 if denver else 15
    a, = np.flatnonzero(mapping == field)
    target = datetime(2023, 12, 1, 13, 45) if denver else datetime(2023, 12, 13, 6)
    i = dates.index(target)
    result = dict(log_field=int(field), zone=str(z['zones'][a]), shadow=shadow(z),
                  snapshots=[event(z, t, a) for t in ([i-7, i, i+3, i+27] if denver
                                                       else [i-1, i, i+1, i+2])])
    if denver:
        prior = [float(abs(scores(z, k)[a])) for k in range(i-4, i)]
        v = scores(z, i)
        result.update(score=float(v[a]), prior_abs=prior, median_abs=float(np.median(prior)),
                      ambiguous_fields=[int(mapping[x]) for x in np.flatnonzero((v > .45) & (v < .62))])
    else:
        first = next(k for k in range(i-36, i) if z['action'][k, z['zone_ahu'][a]])
        result.update(first_run_in_3h=dates[first].isoformat())
    return result


def report(stage):
    old = read(core.rb.REPO_ROOT / "team/research/nmindui_20261209/R27_COMPARISON.json")
    receipt = read(stage/"verified.json")
    frozen = core.FrozenInputs.capture(True)
    check(receipt['source'] == frozen.sha and receipt['status'] == 'VERIFIED_TRACE_ONLY',
          'source or diagnostic status')
    jobs = runner.jobs(stage)
    check(set(receipt["pins"]) == {j.directory.name for j in jobs}, 'membership')
    results = {}
    for job in jobs:
        dates, z, mapping, arm = load_arm(job, frozen, receipt['pins'][job.directory.name], old)
        results.setdefault(job.scenario, {})[job.policy] = dict(**arm, **describe(job, dates, z, mapping))
    frozen.verify()
    return dict(status="VERIFIED_TRACE_ONLY", source=frozen.sha, wall_s=receipt["wall_s"],
                results=results, scope="Post-hoc examples; no new score. Decisions are timestamped "
                "one tick before the reward log. No zone-specific occupancy labels.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with runner.configured_core():
        payload = json.dumps(report(args.stage.resolve()), indent=2, allow_nan=False)
    with args.output.open("x", encoding="utf8") as f:
        f.write(payload+"\n")
