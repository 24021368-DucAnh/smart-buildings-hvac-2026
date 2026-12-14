"""R42 paired DEV-SMALL comparison. Loss and comfort deltas use absolute units."""
import json
from math import isclose
from statistics import mean

from team_tools.audit_thermal41 import KEYS, ROOT, ROSTER, verify
from team_tools.measurements import check, compare, digest, read

ARMS = ('R04', 'M50', 'R41', 'R42')
RUNS = ROOT / 'artifacts/thermal41/runs/r42'


def summarize(cases):
    check(tuple(c['case'] for c in cases) == tuple(ROSTER), 'wrong or missing cases')
    for case in cases:
        check(set(case['arms']) == set(ARMS), 'incomplete comparison')
        for arm in case['arms'].values():
            loss, comfort, cost, carbon = arm['values']
            check(arm['guarded'] == 0, 'fallback')
            check(loss > 0 and abs(loss-comfort-cost-carbon) < 1e-8, 'invalid components')
    means = {a: mean(c['arms'][a]['values'][0] for c in cases) for a in ARMS}
    failures = {}
    for base in ARMS[:-1]:
        failures[base] = []
        for c in cases:
            a, b = c['arms']['R42']['values'], c['arms'][base]['values']
            if a[0]-b[0] > 1e-7 or a[1]-b[1] > 1e-6:
                failures[base].append(c['case'])
    passed = all(means['R42'] < means[b] and not failures[b] for b in ('M50', 'R04'))
    return dict(mean_loss=means, failed_cases=failures, gate_passed=passed,
                reduction_pct={a: 100*(1-means['R42']/means[a]) for a in ARMS[:-1]})


def expected_inputs(i):
    layout = read(ROOT / 'evidence/M50.manifest.json')
    paths = {spec['path'] for spec in layout['sources']}
    paths.update('team/research/nmindui_20261209/' + name for name in
                 ('conformal_thermal_mpc.py', 'trust_decision.py'))
    paths.update(f'smart_buildings/training_scenarios/{ROSTER[i]}/{name}' for name in
                 ('config.gin', 'config.yaml', 'floor_plan.npy', 'zone_map.npy'))
    paths.update(('smart_buildings/evaluate.py', 'configs/benchmark_manifest.yaml',
                  'team_tools/measure_thermal41.py', 'team_tools/batch_thermal41.py', 'uv.lock'))
    return {path: digest(ROOT / path) for path in sorted(paths)}


def portable_pins(pins):
    """Compare the original SHA-256 values across Windows and POSIX runs."""
    normalized = {name.replace('\\', "/"): value for name, value in pins.items()}
    check(len(normalized) == len(pins), "duplicate path after normalization")
    return normalized


def paired_case(root, i):
    arms, streams = {}, {}
    inputs = expected_inputs(i)
    for arm in ARMS:
        folder = root / f'{arm}-{i}'
        record = read(folder / 'result.json')
        for key in ("source", "logs"):
            record[key] = portable_pins(record[key])
        logs = {arm + '/' + name for name in (
            'summary.json', 'reward_components.csv', 'timeseries.csv', 'ahu_log.csv')}
        check(set(record['logs']) == logs | {'events.csv'}, 'log set')
        check(record['source'] == inputs, 'wrong inputs')
        item, rows, _, events = verify(root, i, arm, record=record)
        check(all(row[-1] == v['ahu_on'] for row, (_, v) in
                  zip(events, rows.values(), strict=True)), 'AHU events')
        check(isclose(item['values'][0], -read(folder/arm/'summary.json')['total_reward']/8640,
                           abs_tol=1e-12, rel_tol=0.), 'reward mismatch')
        arms[arm], streams[arm] = item, rows
        if arm == 'R42':
            d = record['metrics']['diagnostics']
            check(d['trust_labels'] == d['ml_transitions'] == 8638 and not d['ml_invalid_steps'],
                  'forecast alignment')
            check(d['coast_checks'] == d['coast_closed_ahus'] + d['coast_kept_ahus'],
                  'closing counter')
            check(d['decision_cool_selected'] == d['precool_deferred_ahu_steps'] and
                  d['decision_close_selected'] == d['coast_kept_ahus'], 'decision counter')
            item['decision'] = {k: v for k, v in d.items() if k.startswith(('decision_', 'trust_'))}
    delta = {}
    for base in ARMS[:-1]:
        compare(streams[base], streams['R42'])
        delta[base] = [x-y for x, y in zip(arms['R42']['values'], arms[base]['values'], strict=True)]
    return dict(case=ROSTER[i], occupied=sum(c[0] > 0 for c, _ in streams['R42'].values()),
                arms=arms, R42_minus=delta, source=inputs)


def aggregate(root):
    cases = [paired_case(root, i) for i in range(len(ROSTER))]
    revisions = {r['revision'] for c in cases for r in c['arms'].values()}
    check(len(revisions) == 1, 'mixed revisions')
    return dict(order=KEYS, steps_per_run=8640, cases=cases, **summarize(cases))


if __name__ == '__main__':
    print(json.dumps(aggregate(RUNS), indent=2, allow_nan=False))
