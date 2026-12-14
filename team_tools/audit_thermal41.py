"""Audit fixed R41 paired results and aggregate by zones for forecasts, by case for control."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean

from team_tools.measurements import read, digest, series, compare, check
from team_tools.run_nmindui_pressure import ROSTER

ROOT = Path(__file__).resolve().parents[1]
ARMS = ('M46','M50','PHYS','R41')
KEYS = ('loss','weighted_comfort_loss','weighted_cost_loss','weighted_carbon_loss')


def portable_pins(pins):
    """Compare the original SHA-256 values across Windows and POSIX runs."""
    normalized = {name.replace('\\', '/'): value for name, value in pins.items()}
    check(len(normalized) == len(pins), 'duplicate path after normalization')
    return normalized


def verify(root, i, arm, *, record=None):
    folder = root/f'{arm}-{i}'
    file = folder/'result.json'
    r = read(file) if record is None else record
    check(r['arm']==arm and r['case']==ROSTER[i] and r['steps']==8640, 'case')
    source = portable_pins(r['source'])
    logs = portable_pins(r['logs'])
    for base, pins in ((ROOT, source), (folder, logs)):
        for k, v in pins.items():
            check(digest(base / k) == v, k)
    m = r['metrics']
    d = m['diagnostics']
    check(d['occupancy_guarded_steps']==0 and m['loss']>0, 'fallback or invalid loss')
    if arm in ('R41','PHYS'):
        check(d['closing_steps']==0 and d['ml_invalid_steps']==0, 'legacy close or invalid features')
        check(d['coast_checks']==d['coast_kept_ahus']+d['coast_closed_ahus'], 'inconsistent close')
        check(d['ml_transitions']==(8638 if arm=='R41' else 0),'unaligned labels')
    rows,_ = series(folder/arm/'summary.json',m)
    keys = ('startup_deferred_ahu_steps', 'split_calls', 'precool_deferred_ahu_steps', 'coast_closed_ahus')
    with (folder/'events.csv').open() as handle:
        events = [tuple(map(int, row)) for row in csv.reader(handle) if not row[0].startswith('#')]
    check(len(events)==8640 and all(len(row)==5 for row in events), 'event count')
    for j,k in enumerate(keys):
        check(sum(row[j] for row in events)==d.get(k,0), k)
    rec = dict(events={k:d.get(k,0) for k in keys}, result_sha256=digest(file), revision=r['revision'], actions=r['action_hash'],
               values=[m[k] for k in KEYS], wall_s=r['wall'], guarded=d['occupancy_guarded_steps'])
    if arm in ('R41','PHYS'):
        rec.update({k:v for k,v in d.items() if k.startswith(('precool_','coast_'))})
    if arm=='R41':
        rec['forecast'] = {k:v for k,v in d.items() if k.startswith('ml_')}
    return rec, rows, source, events


def case(root, i):
    arms, streams, sources, events = {}, {}, [], {}
    for arm in ARMS:
        arms[arm],streams[arm],pins,events[arm] = verify(root,i,arm)
        sources.append(pins)
    check(all(x==sources[0] for x in sources),'inputs')
    contrasts = {}
    for base in ARMS[:-1]:
        compare(streams[base], streams['R41'])
        delta = [x-y for x,y in zip(arms['R41']['values'],arms[base]['values'],strict=True)]
        changes = [(ts.isoformat(), u, v) for ts,u,v in zip(streams[base], events[base], events['R41'], strict=True) if u!=v]
        contrasts[base] = dict(event_difference_count=len(changes), first_event_difference=changes[0] if changes else None,
            delta=delta, within_limits=delta[0]<=1e-7 and delta[1]<=1e-6,
            changed_actions=arms[base]['actions']!=arms['R41']['actions'],
            changed_ahu_counts=sum(v['ahu_on'] != streams[base][ts][1]['ahu_on']
                                   for ts,(_,v) in streams['R41'].items()))
    return dict(case=ROSTER[i], occupied=sum(ctx[0]>0 for ctx,_ in streams['M46'].values()),
                arms=arms, R41_minus=contrasts)


def pool(diagnostics):
    n = sum(d['ml_scored_zone_steps'] for d in diagnostics)
    check(n>0,'missing predictions')
    def avg(key, power=1):
        return math.fsum(d['ml_scored_zone_steps']*d[key]**power for d in diagnostics)/n
    metrics = dict(n=n)
    for model in ('hold','physics','rls','mix'):
        metrics[model] = dict(mae_K=avg(f'ml_mae_{model}_K'),
                              rmse_K=math.sqrt(avg(f'ml_rmse_{model}_K',2)))
    for k in ('ml_cov_plus','ml_cov_minus','ml_interval_coverage'):
        metrics[k]=avg(k)
    count = sum(d['ml_transient_zone_steps'] for d in diagnostics)
    metrics['transient_n'] = count
    if count:
        for model in ('physics', 'mix'):
            metrics[model]['transient_mae_K'] = math.fsum(
                d['ml_transient_zone_steps']*d[f'ml_transient_mae_{model}_K'] for d in diagnostics)/count
    return metrics


def aggregate(root):
    cases = [case(root,i) for i in range(len(ROSTER))]
    means = {a:mean(c['arms'][a]['values'][0] for c in cases) for a in ARMS}
    reduction = {a:100*(1-means['R41']/means[a]) for a in ARMS[:-1]}
    failed = {a:[c['case'] for c in cases if not c['R41_minus'][a]['within_limits']] for a in ARMS[:-1]}
    return dict(event_order=['deferrals','splits','precool','coast','ahu_on'],
                order=KEYS, steps_per_run=8640, cases=cases, mean_loss=means,
                reduction_pct=reduction, failed_cases=failed,
                forecast=pool([c['arms']['R41']['forecast'] for c in cases]))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs',type=Path,default=ROOT/'artifacts/thermal41/runs/dev')
    args=parser.parse_args()
    print(json.dumps(aggregate(args.runs),indent=2,allow_nan=False))
