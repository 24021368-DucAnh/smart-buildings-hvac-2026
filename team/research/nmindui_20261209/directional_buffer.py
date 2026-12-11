"""Experimental signed learner-innovation buffers on attributed R04. AI-assisted.

Not calibrated quantiles: see the predeclared design and half-noise ablation.
"""
import math
import numpy as np
from .pressure_trim import Team3FlowPreservingPressurePolicy


class Team3DirectionalBufferPolicy(Team3FlowPreservingPressurePolicy):
    name = 'team3_directional_buffer'
    BUFFER_SUPPORT = 48
    BUFFER_STARTUP_HOURS = 1.0

    def __init__(self, building_meta_data, action_spec=None, *,
                 buffer_mode='directional', directional_buffer_enabled=True):
        if buffer_mode not in ('off', 'symmetric_half', 'directional'):
            raise ValueError('unknown buffer mode')
        self.buffer_mode = buffer_mode
        self.directional_buffer_enabled = bool(directional_buffer_enabled) and buffer_mode != 'off'
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.negative = self.noise / 2
        self.positive = self.noise / 2
        self.buffer_samples = np.zeros(self.nz, dtype=int)
        self.buffer_valid = np.ones(self.nz, dtype=bool)
        self.buffer_previous_valid = np.ones(self.nz, dtype=bool)
        self.buffer_zone_steps = 0
        self.buffer_eligible_zone_steps = 0
        self.buffer_heat_sum = self.buffer_cool_sum = 0.
        self.buffer_clipped_edges = 0

    def _observe(self, reading):
        super()._observe(reading)
        if not self.directional_buffer_enabled:
            return
        valid = self.buffer_valid & self.buffer_previous_valid
        if self.innovation is not None:
            valid &= np.isfinite(self.innovation)
            error = self.innovation
            self.negative = .95 * self.negative + .05 * np.minimum(np.maximum(-error, 0.), 1.)
            self.positive = .95 * self.positive + .05 * np.minimum(np.maximum(error, 0.), 1.)
            self.buffer_samples[valid] += 1
        self.negative[~valid] = self.noise[~valid] / 2
        self.positive[~valid] = self.noise[~valid] / 2
        self.buffer_samples[~valid] = 0
        self.buffer_previous_valid = self.buffer_valid.copy()

    def _decide(self, obs):
        if not self.directional_buffer_enabled:
            return super()._decide(obs)
        raw = np.asarray(obs, dtype=float).reshape(-1)[self.temp_col]
        info = self.obs_norm.get('zone_air_temperature_sensor', {})
        mean = float(info.get('sample_mean', 295.))
        std = float(info.get('sample_std', math.sqrt(float(info.get('sample_variance', 25.)))))
        native = np.where((raw > 150.) & (raw < 450.), raw, raw * std + mean)
        self.buffer_valid = np.isfinite(native) & (native > 150.) & (native < 450.)
        return super()._decide(obs)

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        if (not self.directional_buffer_enabled or not now or not engaged
                or (hour - self.day_start) % 24. < self.BUFFER_STARTUP_HOURS):
            return low, high, now, engaged
        parent = np.clip(self.BASE_MARGIN + self.MARGIN_SIGMA * self.noise, self.BASE_MARGIN, self.MAX_MARGIN)
        eligible = ((self.buffer_samples >= self.BUFFER_SUPPORT) & self.buffer_valid
                    & np.isclose(low, self.comfort[0] + parent, rtol=0, atol=1e-9)
                    & np.isclose(high, self.comfort[1] - parent, rtol=0, atol=1e-9))
        cold, hot = ((self.negative, self.positive) if self.buffer_mode == 'directional'
                     else (self.noise / 2, self.noise / 2))
        raw_cold = self.BASE_MARGIN + self.MARGIN_SIGMA * cold
        raw_hot = self.BASE_MARGIN + self.MARGIN_SIGMA * hot
        mh = np.clip(raw_cold, self.BASE_MARGIN, self.MAX_MARGIN)
        mc = np.clip(raw_hot, self.BASE_MARGIN, self.MAX_MARGIN)
        self.buffer_eligible_zone_steps += int(eligible.sum())
        self.buffer_heat_sum += float(mh[eligible].sum())
        self.buffer_cool_sum += float(mc[eligible].sum())
        self.buffer_clipped_edges += int(((raw_cold > self.MAX_MARGIN) & eligible).sum() + ((raw_hot > self.MAX_MARGIN) & eligible).sum())
        self.buffer_zone_steps += int((eligible & ((mh != parent) | (mc != parent))).sum())
        return (np.where(eligible, self.comfort[0] + mh, low),
                np.where(eligible, self.comfort[1] - mc, high), now, engaged)

    def experiment_diagnostics(self):
        n = self.buffer_eligible_zone_steps
        return {**super().experiment_diagnostics(), 'buffer_mode': self.buffer_mode,
                'buffer_zone_steps': self.buffer_zone_steps, 'buffer_eligible_zone_steps': n,
                'buffer_heat_mean_K': self.buffer_heat_sum / max(n, 1),
                'buffer_cool_mean_K': self.buffer_cool_sum / max(n, 1),
                'buffer_clipped_edges': self.buffer_clipped_edges}
