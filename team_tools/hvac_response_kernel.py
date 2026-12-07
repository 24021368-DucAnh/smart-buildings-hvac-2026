"""Allocation-light version of the bounded recursive heat estimator."""

import numpy as np
from numba import njit

from team_tools.hvac_lag_response import LagResponse


@njit
def _fit(coefficients, covariance, samples, previous, delta, gap, heat):
    projection = np.empty(3)
    lower, upper = (0., 0., 0.), (.1, .7, .7)
    for i in range(len(delta)):
        older = previous[i]
        previous[i] = heat[i] if np.isfinite(heat[i]) else 0.
        if (not np.isfinite(delta[i]) or abs(delta[i]) > 6
                or not np.isfinite(gap[i]) or not np.isfinite(heat[i])
                or not np.isfinite(older)):
            continue
        features = (gap[i], heat[i], older)
        scale, y = .995, 0.
        for a in range(3):
            s = 0.
            for b in range(3):
                s += covariance[i, a, b] * features[b]
            projection[a] = s
            scale += s * features[a]
            y += coefficients[i, a] * features[a]
        adjustment = min(max(delta[i] - y, -2.5), 2.5) / scale
        for a in range(3):
            val = coefficients[i, a] + projection[a] * adjustment
            coefficients[i, a] = min(max(val, lower[a]), upper[a])
            for b in range(3):
                covariance[i, a, b] = (
                    covariance[i, a, b] - projection[a] * projection[b] / scale
                ) / .995
        samples[i] += 1


@njit
def _project(source, outside, coefficients, previous_heat, horizon):
    projected, response = np.empty(len(source)), np.empty(len(source))
    for i in range(len(source)):
        decay = 1. - coefficients[i, 0]
        fast, delayed = coefficients[i, 1], coefficients[i, 2]
        weight = 1.
        running, prefix = 1., 0.
        for j in range(horizon - 1):
            prefix += weight
            weight *= decay
            running += weight
        drift = outside[i] + (source[i] - outside[i]) * weight * decay
        projected[i] = drift + weight * delayed * previous_heat[i]
        response[i] = max(.16, fast * running + delayed * prefix)
    return projected, response


class FastLagResponse(LagResponse):
    def update(self, temperature, applied_kw):
        if self.pending_sample is None:
            return
        before, gap = self.pending_sample
        self.pending_sample = None
        _fit(self.coefficients, self.covariance, self.samples, self.previous_heat,
             np.asarray(temperature, dtype=float) - before, gap,
             np.asarray(applied_kw, dtype=float))

    def projection(self, temperature, outside, horizon=3):
        source = np.asarray(temperature, dtype=float)
        outside = np.broadcast_to(np.asarray(outside, dtype=float), source.shape)
        return _project(source, outside, self.coefficients, self.previous_heat, horizon)
