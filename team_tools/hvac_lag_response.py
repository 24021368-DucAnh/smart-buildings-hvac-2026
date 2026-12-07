"""Estimate temperature response with separate immediate and pending heat."""

import numpy as np


class LagResponse:
    def __init__(self, count):
        self.count = count
        self.reset()

    def reset(self):
        self.coefficients = np.tile([.015, .10, .15], (self.count, 1))
        self.covariance = np.repeat(np.diag([.02, .40, .40])[None], self.count, axis=0)
        self.samples = np.zeros(self.count, dtype=int)
        self.previous_heat = np.zeros(self.count)
        self.pending_sample = None

    def forget_transition(self):
        self.pending_sample = None
        self.previous_heat.fill(0)

    def remember(self, temperature, outside):
        temp = np.asarray(temperature, dtype=float)
        self.pending_sample = (temp.copy(), np.asarray(outside) - temp)

    def update(self, temperature, applied_kw):
        if self.pending_sample is None:
            return
        before, gap = self.pending_sample
        self.pending_sample = None
        heat = np.asarray(applied_kw, dtype=float)
        x = np.column_stack((gap, heat, self.previous_heat))
        self.previous_heat = np.where(np.isfinite(heat), heat, 0)
        delta = np.asarray(temperature) - before
        valid = np.isfinite(delta) & np.isfinite(x).all(axis=1) & (np.abs(delta) <= 6)
        if not valid.any():
            return
        x, covariance = x[valid], self.covariance[valid]
        v = np.einsum("nij,nj->ni", covariance, x)
        scale = .995 + np.sum(v * x, axis=1)
        error = delta[valid] - np.sum(self.coefficients[valid] * x, axis=1)
        self.coefficients[valid] = np.clip(
            self.coefficients[valid] + v * (np.clip(error, -2.5, 2.5) / scale)[:, None],
            [0, 0, 0], [.10, .7, .7],
        )
        self.covariance[valid] = (
            covariance - v[:, :, None] * v[:, None, :] / scale[:, None, None]
        ) / .995
        self.samples[valid] += 1

    def projection(self, temperature, outside, horizon=3):
        """Predict terminal temperature without a new command, and its new-heat gain."""
        temp, outside = np.asarray(temperature), np.asarray(outside)
        decay = 1 - self.coefficients[:, 0]
        immediate, delayed = self.coefficients[:, 1:].T
        powers = decay[:, None] ** np.arange(horizon)
        passive = outside + (temp - outside) * powers[:, -1] * decay
        projected = passive + powers[:, -1] * delayed * self.previous_heat
        gain = immediate * powers.sum(axis=1) + delayed * powers[:, :-1].sum(axis=1)
        return projected, np.maximum(gain, .16)
