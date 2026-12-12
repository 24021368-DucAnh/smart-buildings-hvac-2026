"""Team 3 R27 same-source Fairbanks screening, AI-assisted. No simulator calls."""
import argparse
import json
import math
from pathlib import Path

from team_tools import run_nmindui_r27 as runner
from team_tools.audit_r26_pair import (
    CASE, STEPS, check, compare, digest, opening_exposure, read, series,
)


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


def gates(base, test, periods):
    return dict(
        no_guards=all(x['diagnostics']['occupancy_guarded_steps'] == 0 for x in (base, test)),
        active=test['diagnostics']['closing_steps'] > 0,
        fewer_closing_commands=periods['close']['ahu_on'] < 0,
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
    compare(*arms)  # checks timestamps, occupancy and weather across both arms
    a, b = map(partition, arms)
    delta = {slot: {key: b[slot][key] - value for key, value in values.items()}
             for slot, values in a.items()}
    check(abs(math.fsum(v["loss"] for v in delta.values())
              - (test["loss"] - base["loss"]) * STEPS) < 1e-6, 'phase mismatch')
    checks = gates(base, test, delta)
    return dict(status='VERIFIED_FAIRBANKS_PAIR', decision='KEEP_R04',
                source_sha=frozen.sha, experiment=stage.name, steps=STEPS, case=CASE,
                screen_passed=all(checks.values()), gates=checks,
                relative_loss_reduction=(base['loss']-test['loss'])/base['loss'],
                rows=report['rows'], evidence=evidence, report_sha256=digest(stage/'report.json'),
                phase_delta_totals=delta, closing_baseline=a["close"], closing_test=b["close"],
                scope='R20 vs R27. Local log times: close 19:00, last_before_close 18:55, '
                'night 19:05 to 02:55, morning 03:00 to 08:55, day 09:00 to 18:50. '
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
