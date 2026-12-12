"""Paired measurement checks used by the R30 audit."""
import csv
from datetime import datetime, timedelta
import hashlib
import json
import math

STEPS = 8640


def check(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def phase(hour):
    if 3 <= hour < 6:
        return '03-06'
    if 6 <= hour < 7:
        return '06-07'
    if 7 <= hour < 9:
        return '07-09'
    if 9 <= hour < 19:
        return '09-19'
    return '19-03'


def records(path):
    with path.open(encoding='utf-8', newline='') as handle:
        yield from csv.DictReader(handle)


def series(summary, metrics):
    data = read(summary)
    keys = ['productivity_weight', 'energy_weight', 'carbon_weight']
    weights = [float(data[key]) for key in keys]
    den = sum(weights)
    fields = ['normalized_productivity_regret', 'normalized_energy_cost',
              'normalized_carbon_emission']
    rows = {}
    prev = None
    reward = summary.with_name('reward_components.csv')
    ahu = summary.with_name('ahu_log.csv')
    for r, a in zip(records(reward), records(ahu), strict=True):
        ts = datetime.fromisoformat(r['timestamp'])
        check(ts == datetime.fromisoformat(a['timestamp']), 'AHU timestamps')
        check(prev is None or ts-prev == timedelta(minutes=5), 'nonconsecutive timestamps')
        prev = ts
        comps = [float(r[k])*w*sign/den for k, w, sign in zip(fields, weights, [-1, 1, 1])]
        loss = -float(r['agent_reward'])
        check(abs(sum(comps)-loss) < 1e-6, 'step reward mismatch')
        running = [int(a[f'ahu_run_cmds_{i}']) for i in range(data['num_ahus'])]
        check(set(running) <= {0, 1}, 'nonbinary AHU command')
        context = (float(r['total_occupancy']), float(a['outside_air']))
        values = dict(loss=loss, comfort=comps[0], cost=comps[1], carbon=comps[2],
                      ahu_on=sum(running), electricity=float(r['electricity_energy_cost']),
                      gas=float(r['natural_gas_energy_cost']))
        check(all(map(math.isfinite, (*context, *values.values()))), 'nonfinite')
        rows[ts] = (context, values)
    check(len(rows) == STEPS, 'wrong length')
    for key in ['loss', 'comfort', 'cost', 'carbon']:
        expected = metrics['loss' if key == 'loss' else f'weighted_{key}_loss']
        check(abs(math.fsum(v[key] for _, v in rows.values())/STEPS - expected)
              < 1e-8, f'{key} mismatch')
    check(sum(v['ahu_on'] for _, v in rows.values()) ==
          metrics['diagnostics']['occupancy_ahu_on_steps'], 'AHU count mismatch')
    return rows, digest(ahu)


def compare(base, candidate):
    check(base.keys() == candidate.keys(), 'timestamp mismatch')
    buckets = {}
    for ts, (context, a) in base.items():
        other, b = candidate[ts]
        check(context == other, 'weather or occupancy mismatch')
        bucket = buckets.setdefault(phase(ts.hour), {key: [] for key in a})
        for key in a:
            bucket[key].append(b[key]-a[key])
    return {slot: {key: math.fsum(values) for key, values in table.items()}
            for slot, table in buckets.items()}


def period(t):
    if t.hour == 19 and t.minute == 0:
        return 'close'
    if t.hour == 18 and t.minute == 55:
        return 'last_before_close'
    if t.hour >= 19 or t.hour < 3:
        return 'night'
    if t.hour < 9:
        return 'morning'
    return 'day'


def partition(rows):
    result = {}
    for ts, (ctx, values) in rows.items():
        slot = result.setdefault(period(ts), {key: [] for key in values})
        for key, value in values.items():
            slot[key].append(value)
    return {name: {key: math.fsum(v) for key, v in metrics.items()}
            for name, metrics in result.items()}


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
