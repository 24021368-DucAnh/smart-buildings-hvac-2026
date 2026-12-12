"""Fairbanks R26 paired screen, run from the exact benchmark checkout.

AI-assisted Team 3. Reads local logs only. No inference or simulation.
"""
import argparse
import csv
from datetime import datetime, timedelta
import hashlib
import json
import math
from pathlib import Path

from team_tools import run_nmindui_r26 as runner

CASE = 'building_train_1/fairbanks_1'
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


def opening_exposure(path, arm, nz):
    """Fairbanks config fixes 06:00 and 294 K. Not the reward or online sensor."""
    occupied = cold = 0
    zone_counts = [0] * nz
    for row, (ts, (context, _)) in zip(records(path), arm.items(), strict=True):
        check(datetime.fromisoformat(row['timestamp']) == ts, 'timeseries timestamp')
        check(float(row['occupancy']) == context[0], 'timeseries occupancy')
        if ts.hour == 6 and context[0] > 0:
            temps = [float(row[f'zone_{z}_temp']) for z in range(nz)]
            check(all(map(math.isfinite, temps)), 'temperature')
            occupied += 1
            cold += int(min(temps) < 294.)
            for z, temp in enumerate(temps):
                zone_counts[z] += int(temp < 294.)
    return dict(occupied_ticks=occupied, ticks_any_zone_below_294K=cold,
                cold_zone_ticks=sum(zone_counts), zones_ever_cold=sum(c > 0 for c in zone_counts),
                zones=nz, timeseries_sha256_at_analysis=digest(path))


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


def gates(base, test):
    d = test['diagnostics']
    return dict(
        no_guards=all(x['diagnostics']['occupancy_guarded_steps'] == 0 for x in (base, test)),
        deferrals=d['startup_deferred_ahu_steps'] > 0,
        vetoes=d['feedback_vetoes'] > 0,
        gain=(base['loss']-test['loss'])/base['loss'] >= 0.001,
        comfort=test['weighted_comfort_loss']-base['weighted_comfort_loss'] <= 1e-6,
    )


def audit(stage):
    core = runner.core
    frozen = core.FrozenInputs.capture(True)
    driver = read(stage/'driver.json')
    report = read(stage/'report.json')
    index = read(stage/'index.json')
    check(driver['source_sha'] == frozen.sha == report['source_sha'], 'wrong checkout')
    check(driver['status'] == report['driver_status'] == 'SUCCEEDED_FULL_PAIR', 'incomplete')
    check(driver['steps'] == report['steps'] == STEPS and driver['suite'] == 'dev_small'
          and driver['workers'] == 1 and driver['retries'] == 0
          and driver['experiment_prefix'] == stage.name, 'protocol')
    check(len(index['attempts']) == 2 and len(report['rows']) == 1, 'membership')
    arms, complete, evidence = [], {}, {}
    for i, (entry, policy) in enumerate(zip(index['attempts'], runner.POLICIES), 1):
        arm_id = f'{stage.name}-{i:03}'
        check((entry['id'], entry['scenario'], entry['policy'], entry['steps'], entry['status'],
               entry['exit_code']) == (arm_id, CASE, policy, STEPS, 'VERIFIED', 0), 'bad arm')
        job = core.Job(stage/arm_id, CASE, policy, STEPS)
        pins = {k: entry[k] for k in core._artifact_pins(job)}
        _, metrics = core._verified_arm(job, frozen, previous=pins)
        complete[CASE, policy] = metrics
        arm, ahu_sha = series(job.summary, metrics)
        evidence_zone = opening_exposure(job.summary.with_name('timeseries.csv'), arm,
                                         read(job.summary)['num_zone_temp_features'])
        arms.append(arm)
        evidence[policy] = {**pins, 'ahu_log_sha256_at_analysis': ahu_sha,
                            'opening': evidence_zone}
        check(core._artifact_pins(job) == pins, 'changed inputs')
    check(core._pair_rows(complete, (CASE,)) == report['rows'], 'report mismatch')
    frozen.verify()
    base, test = complete.values()
    checks = gates(base, test)
    return dict(status='VERIFIED_FAIRBANKS_PAIR', decision='KEEP_R04',
                source_sha=frozen.sha, experiment=stage.name, steps=STEPS, case=CASE,
                screen_passed=all(checks.values()), gates=checks,
                relative_loss_reduction=(base['loss']-test['loss'])/base['loss'],
                rows=report['rows'], evidence=evidence, report_sha256=digest(stage/'report.json'),
                phase_delta_totals=compare(*arms), scope='Local time, end-exclusive bins. '
                'Descriptive only. AHU and zone logs hashed at analysis, not producer-bound. '
                'Single case, no leaderboard or full-suite claim.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    with runner.configured_core():
        result = audit(args.stage.resolve())
    payload = json.dumps(result, indent=2, allow_nan=False)
    with args.output.open('x', encoding='utf8') as handle:
        handle.write(payload+'\n')
    print(result['status'], result['gates'])
