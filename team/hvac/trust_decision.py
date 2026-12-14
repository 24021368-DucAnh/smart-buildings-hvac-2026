"""R42: trust-weighted decision gate comparing M50 and R41 on the current state."""

import numpy as np

from .thermal_mpc import ThermalMPCPolicy


class TrustDecisionPolicy(ThermalMPCPolicy):
    """Gate R41 cooling delays and closing keeps against M50 using delayed forecast errors."""

    name = "team3_trust_r42"

    def __init__(self, meta, action_spec=None, *, decision_enabled=True):
        self.decision_enabled = decision_enabled
        super().__init__(meta, action_spec)

    def reset(self):
        super().reset()
        self.trust = ForecastTrust(self.nz)
        self.decisions = dict(
            close_checks=0, close_selected=0, cool_checks=0, cool_selected=0, scored=0
        )

    def _update_learner(self, obs, estimate):
        pending = self.learner.pending
        super()._update_learner(obs, estimate)
        if not self.decision_enabled:
            return
        if self.learner.pending is None:
            self.trust = ForecastTrust(self.nz)
        elif pending is not None:
            physics, _, _, _, correction = pending
            self.trust.observe(self.seen, physics, physics + correction)

    def _accept(self, args, base, proposal, period):
        self.decisions[period + "_checks"] += 1
        if self.trust.count < self.learner.SCORE_WARMUP:
            return False
        group, temp, low, high, load, mass, outside, water, max_flow = args
        flow = self.last_flow[group]
        back = float(flow @ temp / max(flow.sum(), 1e-9))
        pair = {k: np.stack([base[k], proposal[k]]) for k in base if k != "miss"}
        power = self._energy(pair, back, outside, water, self._other_pump(group, water))
        states = np.broadcast_to(temp, (2, len(group)))
        physics = self._predict(group, states, mass, load, pair)
        learned = self._predict_ml(group, states, mass, load, pair, outside, max_flow, True)
        noise = self.noise[group]
        lower = np.stack([physics - noise, learned - self.learner.q_minus[group]])
        upper = np.stack([physics + noise, learned + self.learner.q_plus[group]])
        # shortcut: scores 1-step target band at t=0 rather than opening horizon (vetoed Atlanta delays)
        risk = np.maximum(np.maximum(low - lower, upper - high), 0.0).transpose(1, 2, 0)
        self.decisions["scored"] += 1
        selected = prefer_proposal(power, risk, self.trust.weights[group])
        self.decisions[period + "_selected"] += int(selected)
        return selected

    def _should_coast_close(self, *args):
        off = super()._should_coast_close(*args)
        if off or not self.decision_enabled:
            return off
        state, keep = args[:-1], args[-1]
        return not self._accept(state, self._base_plan(*state, False), keep, "close")

    def _cool_schedule(self, *args):
        delay = super()._cool_schedule(*args)
        if delay is None or not self.decision_enabled:
            return delay
        state, start = args[:-1], args[-1]
        return delay if self._accept(state, start, delay, "cool") else None

    def _targets(self, obs, estimate, hour, day):
        # Reopen M50's closing OFF decision only to score it against R41 at the same state.
        self.closing_enabled = self.decision_enabled
        self.previous_closes = self.closing_steps
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        if self.decision_enabled:
            self.at_closing_step &= self.closing_steps > self.previous_closes
            engaged = engaged or self.at_closing_step
        return low, high, now, engaged

    def _check_closing_boundary(self, obs, hour, now, engaged):
        super()._check_closing_boundary(
            obs, hour, now, engaged or self.closing_steps > self.previous_closes
        )

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            "trust_labels": self.trust.count,
            **{"decision_" + k: v for k, v in self.decisions.items()},
        }


class ForecastTrust:
    """Exponentially smoothed 1-step MAE weights for [physics, R41 mixture] per zone."""

    def __init__(self, zones):
        self.errors = np.zeros((zones, 2))
        self.count = 0

    def observe(self, reading, physics, mixture):
        errors = np.abs(reading[:, None] - np.column_stack((physics, mixture)))
        if not np.isfinite(errors).all():
            self.errors.fill(0.0)
            self.count = 0
            return
        self.errors *= 0.95
        self.errors += 0.05 * errors
        self.count += 1

    @property
    def weights(self):
        shifted = self.errors - self.errors.min(axis=1, keepdims=True)
        scores = np.exp(-20.0 * shifted)
        return scores / scores.sum(axis=1, keepdims=True)


def prefer_proposal(energy, risk, weights):
    """Select R41 (row 1) over M50 (row 0) if worst-case zone risk stays bounded and cost drops."""
    if not all(np.isfinite(x).all() for x in (energy, risk, weights)):
        return False
    worst = risk.max(axis=2)
    if np.any(worst[1] > worst[0] + 1e-8):
        return False
    score = np.asarray(energy) + ThermalMPCPolicy.COMFORT_W_PER_K * (risk * weights).sum(axis=(1, 2))
    return bool(score[1] < score[0] - 1e-6)
