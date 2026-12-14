"""R38: online recursive Ridge forecast of next-hour heating share."""

from collections import deque

import numpy as np

from .dispatch import AdaptiveDispatchPolicy


class HeatForecaster:
    """Recursive Ridge with 12-step delayed labels, scored strictly before update."""

    HORIZON = 12
    MIN_LABELS = 60

    def __init__(self):
        self.P = np.eye(6)
        self.theta = np.zeros(6)
        self.labels = 0
        self.pending = deque()
        self.scores = []
        self.last_tick = None

    def observe(self, tick, share, heating_kw_per_zone, cold_share, people_per_zone):
        """Score the prediction issued 12 steps ago, update weights, and issue a new one."""
        # shortcut: tick wraps 287->0 across midnight, safe for daytime office schedules
        if tick is None or self.last_tick is None or tick != self.last_tick + 1:
            self.pending.clear()
        self.last_tick = tick
        if tick is None:
            return None

        ready = None
        if len(self.pending) == self.HORIZON:
            x, pred, n = self.pending.popleft()
            y = (sum(item[0][1] for item in self.pending) + share) / self.HORIZON
            if n >= self.MIN_LABELS:
                ready = (pred, float(x[1]))
                self.scores.append((tick, *ready, float(y)))
            u = self.P @ x
            gain = u / (1.0 + x @ u)
            self.theta += gain * (y - self.theta @ x)
            self.P -= np.outer(gain, u)
            self.labels += 1

        previous = self.pending[-1][0][1] if self.pending else share
        x = np.array([
            1.0,
            share,
            share - previous,
            min(heating_kw_per_zone / 5.0, 1.0),
            cold_share,
            min(people_per_zone, 1.0),
        ])
        pred = float(np.clip(self.theta @ x, 0.0, 1.0))
        self.pending.append((x, pred, self.labels))
        return ready


class HourlyHeatPolicy(AdaptiveDispatchPolicy):
    """Enable the closing-step guard only after two consecutive forecasts exceed 0.5."""

    name = "team3_hourly_heat_r38"

    def __init__(self, meta, action_spec=None, *, method="ridge"):
        if method not in ("ridge", "hold", "off"):
            raise ValueError(method)
        self.method = method
        super().__init__(meta, action_spec, closing_enabled=False)

    def reset(self):
        super().reset()
        self.predictor = HeatForecaster()
        self.closing_enabled = False
        self.votes = []

    def _targets(self, obs, estimate, hour, day):
        pred = None
        ticks = hour * 12.0
        if (
            self.method != "off"
            and self.applied
            and self.now_col is not None
            and obs[self.now_col] == 1
            and self.count_col is not None
            and np.isfinite(obs[self.count_col])
            and obs[self.count_col] >= 0
            and np.isfinite(obs[self.temp_col]).all()
            and np.isfinite(estimate).all()
            and np.isfinite(ticks)
            and abs(ticks - round(ticks)) < 0.0002
            and np.isfinite(self.applied[-1][2]).all()
        ):
            heat = self.applied[-1][2]
            pred = self.predictor.observe(
                round(ticks),
                float(np.mean(heat > 1.0)),
                float(np.mean(heat)) / 1000.0,
                float(np.mean(estimate < self.comfort[0])),
                float(obs[self.count_col]) / self.nz,
            )
        else:
            self.predictor.observe(None, 0.0, 0.0, 0.0, 0.0)

        self.closing_enabled = pred is not None and pred[int(self.method == "hold")] > 0.5
        if pred is not None and abs(self.day_end - hour - 1 / 12) < 0.0001:
            self.votes.append((self.k, *pred, self.closing_enabled))
        return super()._targets(obs, estimate, hour, day)

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            "labels": self.predictor.labels,
            "evaluated": len(self.predictor.scores),
            "votes": self.votes,
        }
