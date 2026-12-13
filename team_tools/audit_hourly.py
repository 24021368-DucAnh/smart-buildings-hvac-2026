"""Verify raw run pins and score forecasts separately from the paired control test."""
import argparse
import json
from pathlib import Path
from statistics import mean

import numpy as np

from team_tools.measurements import check, compare, digest, read, series

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / 'artifacts/hourly/runs'
METRICS = ('loss', 'weighted_comfort_loss', 'weighted_cost_loss', 'weighted_carbon_loss')


def forecast(scores):
    err = scores[:, 1:3] - scores[:, 3:]
    return dict(n=len(scores), mae=np.abs(err).mean(axis=0).tolist(),
                rmse=np.sqrt(np.mean(err**2, axis=0)).tolist(),
                threshold_errors=((scores[:, 1:3] > .5) != (scores[:, 3:] > .5)).sum(axis=0).tolist())


def load(folder, arm, root):
    file = folder / 'result.json'
    r = read(file)
    check(r['arm'] == arm and r['steps'] == 8640, str(file))
    for base, pins in [(root, r['source']), (folder, r['logs'])]:
        for path, h in pins.items():
            check(digest(base / path) == h, path)
    m = r['metrics']
    diag = m['diagnostics']
    check(diag['occupancy_guarded_steps'] == 0, 'fallback')
    rows, _ = series(folder / arm / 'summary.json', m)
    info = dict(result_sha256=digest(file), revision=r.get('revision'),
                actions=r['action_hash'], metrics=[m[k] for k in METRICS],
                closes=diag.get('closing_steps', 0), guarded=diag['occupancy_guarded_steps'])
    return r, rows, info


def audit(tag, baseline, old_root, i, hold):
    arms = ['M46', 'R38'] + (['HOLD'] if hold else [])
    records = {}
    for arm in arms:
        group = baseline if arm == 'M46' else RUNS / tag
        root = old_root if arm == 'M46' else ROOT
        records[arm] = load(group / f'{arm}-{i}', arm, root)
    a, rows, info = records['M46']
    for arm in arms[1:]:
        b, test, candidate = records[arm]
        check(a['case'] == b['case'], 'case')
        common = a['source'].keys() & b['source'].keys()
        check(len(common) >= 13 and all(a['source'][p] == b['source'][p] for p in common), 'pins')
        check(all(p in common or p.endswith('/measure.py') for p in a['source']), 'unmatched base')
        compare(rows, test)
        delta = [v-u for u, v in zip(info['metrics'], candidate['metrics'], strict=True)]
        candidate.update(delta_vs_m46=delta, within_limits=delta[0] <= 1e-7 and delta[1] <= 1e-6)
    path = RUNS / tag / f'R38-{i}' / 'pred.csv'
    scores = np.loadtxt(path, delimiter=',')
    check(len(scores) == records['R38'][0]['metrics']['diagnostics']['evaluated'], 'prediction count')
    check(np.isfinite(scores).all() and ((scores[:, 1:] >= 0) & (scores[:, 1:] <= 1)).all(), 'scores')
    at_end = np.flatnonzero(scores[:, 0] == 227)
    check(len(at_end) and (scores[at_end-1, 0] == 226).all(), '18:50/18:55')
    gate = (scores[at_end, 1:3] > .5) & (scores[at_end-1, 1:3] > .5)
    row = dict(case=a['case'], occupied_steps=sum(ctx[0] > 0 for ctx, _ in rows.values()),
               arms={name: rec[2] for name, rec in records.items()},
               forecast=forecast(scores), last_hour=forecast(scores[at_end]),
               discordant_votes=int((gate[:, 0] != gate[:, 1]).sum()))
    print(i, row['case'], [x['closes'] for x in row['arms'].values()],
          row['arms']['R38']['delta_vs_m46'][:2], row['discordant_votes'])
    return row, scores


def group(ids, args):
    rows, scores = zip(*(audit(args.tag, args.baseline, args.root, i, args.hold) for i in ids))
    check(len({r['case'] for r in rows}) == len(rows), 'duplicate case')
    losses = {a: mean(r['arms'][a]['metrics'][0] for r in rows) for a in rows[0]['arms']}
    gains = {a: 100*(1 - loss/losses['M46']) for a, loss in losses.items()}
    all_scores = np.vstack(scores)
    passed = (gains['R38'] >= .1 and all(r['arms']['R38']['within_limits'] for r in rows)
              and any(r['arms']['R38']['actions'] != r['arms']['M46']['actions'] for r in rows))
    print(losses, gains, passed)
    return dict(cases=rows, mean_loss=losses, reduction_pct=gains, r38_passed=passed,
                pooled=forecast(all_scores), last_hour=forecast(all_scores[all_scores[:, 0] == 227]))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tag', default='dev')
    p.add_argument('--baseline', type=Path, default=RUNS / 'dev')
    p.add_argument('--root', type=Path, default=ROOT)
    p.add_argument('--hold', action='store_true')
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    result = dict(metrics=list(METRICS), forecast_order=['ridge', 'hold'],
                  forecast_trace='R38', dev_small=group(range(5), args),
                  extra_train8=group((5, 6), args))
    with args.output.open('x') as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
