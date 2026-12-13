"""R39. Replay delayed residual learning on M46 traces. AI-assisted."""
import argparse
import json
from collections import deque
from pathlib import Path

import numpy as np

from team.research.nmindui_20261209.heat_forecast import HeatForecaster
from team_tools.measurements import check, digest, read

H = HeatForecaster.HORIZON


class ResidualHeat:
    """Learn corrections to a flat trajectory, separately at opening and later."""

    def __init__(self):
        self.theta = np.zeros((2, 6))
        self.P = np.array([np.eye(6), np.eye(6)])
        self.history = deque(maxlen=H)
        self.last = None

    def step(self, tick, h, kw, cold):
        if tick is None or self.last is None or tick != self.last + 1:
            self.history.clear()
        self.last = tick
        if tick is None:
            return None
        ready = None
        if len(self.history) == H:
            old, _, _, phase, x, ready = self.history[0]
            y = (sum(row[0] for row in self.history) - old + h) / H
            p, w = self.P[phase], self.theta[phase]
            u = p @ x
            gain = u / (1. + x @ u)
            w += gain * (y - old - w @ x)
            p -= np.outer(gain, u)
        # If a lag isn't available, use the earliest value from this session.
        hist = self.history
        features = [h - hist[-min(len(hist), lag)][0] for lag in (1,3,6,12)] if hist else [0.]*4
        x = np.array(features + ([(kw-hist[0][1])/5., cold-hist[0][2]] if hist else [0.,0.]))
        phase = int(len(hist) == H)
        pred = float(np.clip(h + self.theta[phase] @ x, 0., 1.))
        hist.append((h, kw, cold, phase, x, pred))
        return ready


class HeatExperts:
    """Delayed exponential weighting of persistence and R39, with a pooled control."""

    def __init__(self):
        self.loss = np.zeros((5, 2))
        self.pending = deque()
        self.last = None

    def step(self, tick, h, correction):
        if tick is None or self.last is None or tick != self.last + 1:
            self.pending.clear()
        self.last = tick
        if tick is None:
            return None
        full = len(self.pending) == H
        context = int(full)*2 + int(h > .5)
        ready = None
        if full:
            old, predictions, ready = self.pending.popleft()
            y = (sum(row[1][0] for row in self.pending) + h) / H
            self.loss[[old, 4]] += np.abs(predictions-y)
        current = np.array([h, correction])
        scores = self.loss[[4,context]]
        weights = np.exp(-10.*(scores-scores.min(axis=1, keepdims=True)))
        forecast = (weights @ current) / weights.sum(axis=1)
        self.pending.append((context, current, forecast))
        return ready


def replay(data, experts=False):
    mix = HeatExperts() if experts else None
    ridge, residual = HeatForecaster(), ResidualHeat()
    low = data['comfort'][0]
    rows = []
    for k, (clock, trace) in enumerate(zip(data['clock'], data['trace'], strict=True)):
        hour, _, n, now = clock
        _, estimate, _, _, coil, _ = trace
        if k == 0 or not now:
            ridge.observe(None, 0, 0, 0, 0)
            residual.step(None, 0, 0, 0)
            if mix:
                mix.step(None, 0, 0)
            continue
        tick = round(hour*12)
        h, kw, cold = float(np.mean(coil > 1.)), float(coil.mean()/1000.), float(np.mean(estimate < low))
        pred = residual.step(tick, h, kw, cold)
        if mix:
            mixture = mix.step(tick, h, residual.history[-1][-1])
        late = ridge.observe(tick, h, kw, cold, n/len(coil))
        if late is not None:
            _, r38, hold, target = ridge.scores[-1]
            rows.append([tick, target, hold, r38, pred] + (mixture.tolist() if mix else []))
    a = np.array(rows)
    check(np.isfinite(a).all() and len(a) > 0, 'non-finite or missing')
    return a


def metrics(a):
    diff = a[:,2:] - a[:,1:2]
    return dict(n=len(a), mae=np.mean(abs(diff),axis=0).tolist(),
                rmse=np.sqrt(np.mean(diff**2,axis=0)).tolist())


def report(a):
    end = np.flatnonzero(a[:,0] == 227)
    check(len(end) and (a[end-1,0] == 226).all(), 'closing alignment')
    yes = (a[end,2:] > .5) & (a[end-1,2:] > .5)
    return dict(all=metrics(a), ending_1855=metrics(a[end]),
                votes=yes.sum(axis=0).tolist(),
                differences_vs_hold=(yes != yes[:,:1]).sum(axis=0).tolist())


def group(base, indices, experts):
    arrays, results = [], []
    for i in indices:
        folder = base / f'M46-{i}'
        r = read(folder/'result.json')
        path = folder/'trace.npz'
        check(r['arm'] == 'M46' and r['steps'] == 8640 and
              digest(path) == r['logs']['trace.npz'], 'trace pin')
        with np.load(path) as data:
            check(len(data['clock']) == 8640, 'incomplete')
            a = replay(data, experts)
        arrays.append(a)
        results.append(dict(case=r['case'], trace_sha256=digest(path), **report(a)))
    return dict(cases=results, pooled=report(np.vstack(arrays)))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('baseline', type=Path)
    p.add_argument('output', type=Path)
    p.add_argument('--experts', action='store_true', help='also run R40 pooled and contextual')
    args = p.parse_args()
    order = ['hold','R38','R39'] + (['pooled', 'contextual'] if args.experts else [])
    results = dict(order=order, dev_small=group(args.baseline,range(5),args.experts),
                   extra_train8=group(args.baseline,(5,6),args.experts))
    for key in ['dev_small','extra_train8']:
        print(key, results[key]['pooled'])
    with args.output.open('x') as stream:
        print(json.dumps(results, indent=2, allow_nan=False), file=stream)
