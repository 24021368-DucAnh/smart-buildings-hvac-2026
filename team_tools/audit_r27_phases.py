"""Offline phase check at the locked R27 comparison checkout. AI-assisted."""
import argparse
import math
from pathlib import Path

from team_tools import run_r27_comparison as tri
from team_tools.audit_r26_pair import check, compare, digest, read, series, records
from datetime import datetime
from team_tools.audit_r27_pair import partition


def phase_contrast(base, test):
    compare(base, test)  # require identical timestamps, weather and headcount
    a, b = partition(base), partition(test)
    delta = {slot: {k: b[slot][k] - v for k, v in row.items()} for slot, row in a.items()}
    return dict(delta=delta, closing_on_before=a['close']['ahu_on'],
                closing_on_after=b['close']['ahu_on'],
                fewer_closing_commands=delta['close']['ahu_on'] < 0)


def afternoon(path, arm):
    """Describe risk when the building has occupants. Per-zone headcount is unknown."""
    days = {}
    for row, (ts, (ctx, metrics)) in zip(records(path), arm.items(), strict=True):
        check(datetime.fromisoformat(row["timestamp"]) == ts and
              float(row["occupancy"]) == ctx[0], "zone logs out of sync")
        if 13 <= ts.hour < 19 and ctx[0] > 0:
            temps = {k: float(x) for k, x in row.items() if k.startswith("zone_") and k.endswith("_temp")}
            check(temps and all(map(math.isfinite, temps.values())), "invalid zone readings")
            d = days.setdefault(ts.date().isoformat(), dict(comfort=0., cold_ticks=0, hot_ticks=0,
                                                          lowest_K=math.inf, highest_K=-math.inf))
            d["comfort"] += metrics["comfort"]
            cold, hot = min(temps.values()), max(temps.values())
            d["cold_ticks"] += int(cold < 292.)
            d["hot_ticks"] += int(hot > 299.)
            if cold < d["lowest_K"]:
                d.update(lowest_K=cold, coldest_field=min(temps, key=temps.get))
            d["highest_K"] = max(hot, d["highest_K"])
    return days


def peak_risk(base, test):
    check(base.keys() == test.keys() and test, "afternoon timestamps differ or missing")
    diffs = {day: v["comfort"]-base[day]["comfort"] for day, v in test.items()}
    peak = max(diffs, key=lambda day: abs(diffs[day]))
    return dict(day=peak, delta_at_peak=diffs[peak], delta_all=math.fsum(diffs.values()),
                baseline=base[peak], candidate=test[peak])


def audit(stage):
    core = tri.core
    progress = read(stage/'progress.json')
    report = read(stage/'comparison.json')
    frozen = core.FrozenInputs.capture(True)
    check(progress['status'] == report['status'] == 'VERIFIED_FULL_SUITE_ASSEMBLY',
          'comparison is incomplete')
    check(progress['source_sha'] == report['source_sha'] == frozen.sha, 'checkout mismatch')
    check(progress['retries'] == 0 and progress['concurrent'] == report['concurrent_limit']
          and 1 <= progress['concurrent'] <= 4 and progress['wall_s'] <= tri.BUDGET,
          'resource protocol mismatch')
    rebuilt = tri.verify(stage, frozen, progress['pins'])
    check(all(report[k] == v for k, v in rebuilt.items()), 'changed report or receipts')
    details = {}
    jobs = tri.jobs(stage)
    for case in core.ROSTER:
        config = (core.rb.DEFAULT_SCENARIOS/case/'config.gin').read_text(encoding='utf8').splitlines()
        check('evening_start_hour = 19' in config and 'time_step_sec = 300' in config,
              'phase definition is specific to the current schedule')
        arms, logs, days, zone_pins = {}, {}, {}, {}
        for job in jobs:
            if job.scenario == case:
                arms[job.policy], logs[job.policy] = series(job.summary, report['metrics'][case][job.policy])
                path = job.summary.with_name("timeseries.csv")
                days[job.policy] = afternoon(path, arms[job.policy])
                zone_pins[job.policy] = digest(path)
        contrasts = {}
        for baseline in (tri.R04, tri.R20):
            data = phase_contrast(arms[baseline], arms[tri.R27])
            expected = report['metrics'][case][tri.R27]['loss']-report['metrics'][case][baseline]['loss']
            check(abs(math.fsum(v['loss'] for v in data['delta'].values())/core.FULL_STEPS - expected)
                  < 1e-8, 'phase totals mismatch')
            data['afternoon_peak'] = peak_risk(days[baseline], days[tri.R27])
            contrasts[baseline] = data
        details[case] = dict(contrasts=contrasts, ahu_sha256_at_analysis=logs, zone_sha256_at_analysis=zone_pins,
                             nonempty_close=sum(ctx[0] > 0 for t, (ctx, _) in arms[tri.R27].items()
                                                if t.hour == 19 and t.minute == 0))
    frozen.verify()
    for job in jobs:
        check(core._artifact_pins(job) == progress['pins'][job.directory.name], 'input changed')
    return dict(status='VERIFIED_PHASE_LOGS', source_sha=frozen.sha,
                comparison_sha256=digest(stage/'comparison.json'), cases=details,
                scope='DEV-SMALL. Local log timestamps, cumulative candidate minus parent. '
                'AHU and zone hashes recorded at analysis. Observational decomposition only.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('stage', type=Path)
    p.add_argument('output', type=Path)
    args = p.parse_args()
    check(not args.output.exists(), 'choose a new output')
    with tri.configured():
        result = audit(args.stage.resolve())
    tri.core.rb.atomic_write_json(args.output, result)
    print(result['status'])
