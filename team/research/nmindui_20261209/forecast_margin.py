"""Signed forecast-error quantiles for occupied R04 comfort margins.

Online pinball-loss updates follow the quantile-gradient idea described by
Angelopoulos et al. (arXiv:2307.16895). Bounded buffers are experimental and
have no distribution-free comfort guarantee. Team 3, AI-assisted adaptation.
"""

import math

import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy


class Team3ForecastMarginPolicy(Team3FlowPreservingPressurePolicy):
    name = "team3_forecast_margin_r08"
    MARGIN_TAIL_RATE = 0.05
    MARGIN_LEARNING_STEP_K = 0.01
    MARGIN_WARMUP_SAMPLES = 48
    MARGIN_STARTUP_HOURS = 0.0

    def __init__(self, building_meta_data, action_spec=None, *, forecast_margin_enabled=True):
        self.forecast_margin_enabled = bool(forecast_margin_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.margin_quantiles = np.full((2, self.nz), 0.075)
        self.margin_sample_counts = np.zeros(self.nz, dtype=int)
        self.margin_forecasts = []
        self.margin_valid_readings = np.zeros(self.nz, dtype=bool)
        self.margin_feedback_zone_samples = 0
        self.margin_used_steps = 0

    def _observe(self, reading):
        super()._observe(reading)
        if not self.forecast_margin_enabled:
            return
        ready = [item for item in self.margin_forecasts if item[0] <= self.k]
        self.margin_forecasts = [item for item in self.margin_forecasts if item[0] > self.k]
        for due, forecast, issued_valid, issued_quantiles in ready:
            if due != self.k:
                continue
            error = reading - forecast
            valid = self.margin_valid_readings & issued_valid & np.isfinite(error)
            if not np.any(valid):
                continue
            scores = np.stack((-error[valid], error[valid]))
            quantiles = self.margin_quantiles[:, valid]
            quantiles += self.MARGIN_LEARNING_STEP_K * (
                (scores > issued_quantiles[:, valid]).astype(float) - self.MARGIN_TAIL_RATE)
            self.margin_quantiles[:, valid] = np.clip(
                quantiles, 0., self.MAX_MARGIN - self.BASE_MARGIN)
            self.margin_sample_counts[valid] += 1
            self.margin_feedback_zone_samples += int(np.count_nonzero(valid))

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        if (not self.forecast_margin_enabled or not now or not engaged
                or (hour - self.day_start) % 24.0 < self.MARGIN_STARTUP_HOURS):
            return low, high, now, engaged
        inherited = np.clip(self.BASE_MARGIN + self.MARGIN_SIGMA * self.noise,
                            self.BASE_MARGIN, self.MAX_MARGIN)
        # Only replace ordinary occupied targets; released rooms keep their bands.
        eligible = ((self.margin_sample_counts >= self.MARGIN_WARMUP_SAMPLES)
                    & np.isclose(low, self.comfort[0] + inherited, rtol=0, atol=1e-9)
                    & np.isclose(high, self.comfort[1] - inherited, rtol=0, atol=1e-9))
        if np.any(eligible):
            low = np.where(eligible, self.comfort[0] + self.BASE_MARGIN + self.margin_quantiles[0], low)
            high = np.where(eligible, self.comfort[1] - self.BASE_MARGIN - self.margin_quantiles[1], high)
            self.margin_used_steps += 1
        return low, high, now, engaged

    def _decide(self, obs):
        if not self.forecast_margin_enabled:
            return super()._decide(obs)
        obs = np.asarray(obs, dtype=float).reshape(-1)
        info = self.obs_norm.get("zone_air_temperature_sensor", {})
        mean = float(info.get("sample_mean", 295.))
        std = float(info.get("sample_std", math.sqrt(float(info.get("sample_variance", 25.)))))
        raw = obs[self.temp_col]
        native = np.where((raw > 150.) & (raw < 450.), raw, raw * std + mean)
        self.margin_valid_readings = np.isfinite(native) & (native > 150.) & (native < 450.)
        hour, _ = self._clock(obs)
        action = super()._decide(obs)
        record = self.applied[-1]
        if record[3]:
            # At call k the sensor is one step old. The issued action's outcome
            # arrives at call k+2. Keep this forecast before later model updates.
            forecast = self._step_model(self.debug[0], record, self._mode_load(record[3]))
            service_band = ((self.debug[1] >= self.comfort[0])
                            & (self.debug[2] <= self.comfort[1]))
            stable_period = (hour - self.day_start) % 24.0 >= self.MARGIN_STARTUP_HOURS
            issued_valid = self.margin_valid_readings & service_band & stable_period
            self.margin_forecasts.append((self.k + 1, forecast.copy(),
                                          issued_valid.copy(), self.margin_quantiles.copy()))
        return action

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            "margin_feedback_zone_samples": self.margin_feedback_zone_samples,
            "margin_used_steps": self.margin_used_steps,
            "margin_cold_mean_K": float(self.margin_quantiles[0].mean()),
            "margin_hot_mean_K": float(self.margin_quantiles[1].mean()),
        }
