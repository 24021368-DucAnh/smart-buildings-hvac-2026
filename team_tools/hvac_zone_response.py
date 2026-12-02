"""Bounded online model of the next zone temperature change."""

import numpy as np


class ZoneResponse:
    """Predict ΔT from outdoor minus indoor temperature and signed heat kW.

    Start with a shared prior. Each zone updates independently on pairs of
    consecutive observations and the issued heat estimate between them.
    Coefficients are estimates in K/K and K/kW per step, respectively.
    """

    def __init__(self, count):
        self.count = count
        self.reset()

    def reset(self):
        self.coefficients = np.tile([.015, .25], (self.count, 1))
        self.covariance = np.broadcast_to(np.diag([.02, 1.0]), (self.count, 2, 2)).copy()
        self.accepted = np.zeros(self.count, dtype=int)
        self.control_samples = np.zeros(self.count, dtype=int)
        self.previous = None

    def remember(self, temperature, outside, heat_kw):
        temp = np.asarray(temperature, dtype=float)
        features = np.column_stack((np.asarray(outside) - temp, heat_kw))
        self.previous = (temp.copy(), features)

    def update(self, temperature):
        if self.previous is None:
            return
        old, features = self.previous
        self.previous = None
        delta = np.asarray(temperature) - old
        valid = np.isfinite(delta) & np.isfinite(features).all(axis=1) & (np.abs(delta) <= 6)
        if not valid.any():
            return
        x, covariance = features[valid], self.covariance[valid]
        projection = np.einsum("nij,nj->ni", covariance, x)
        denominator = .995 + (projection * x).sum(axis=1)
        error = delta[valid] - (self.coefficients[valid] * x).sum(axis=1)
        adjustment = projection * (np.clip(error, -2.5, 2.5) / denominator)[:, None]
        self.coefficients[valid] = np.clip(
            self.coefficients[valid] + adjustment, [0, .04], [.10, .90],
        )
        self.covariance[valid] = (
            covariance - np.einsum("ni,nj->nij", projection, projection)
            / denominator[:, None, None]
        ) / .995
        self.accepted[valid] += 1
        self.control_samples[valid] += np.abs(x[:, 1]) >= .25

    def observe(self, temperature, outside, heat_kw):
        self.update(temperature)
        self.remember(temperature, outside, heat_kw)

    def demand(self, temperature, outside, low, high):
        temp = np.asarray(temperature, dtype=float)
        # Use three five-minute steps of passive drift and ask for a
        # fraction of the correction now. Fit heat gain only once exercised.
        leakage = np.where(self.accepted >= 12, self.coefficients[:, 0], .015)
        gain = np.where(self.control_samples >= 12, self.coefficients[:, 1], .25)
        projected = temp + 3 * leakage * (outside - temp)
        correction = np.clip(projected, low, high) - projected
        return correction / (3 * gain)
