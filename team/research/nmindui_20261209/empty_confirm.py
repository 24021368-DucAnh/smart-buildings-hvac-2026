"""Adaptive statistical empty-day confirmation on top of Team 3 R04.

Replaces the fixed 1.0-hour morning empty-building delay with an online
sequential stopping rule calibrated from observed peak building occupancy and
latest observed first arrival time. Team 3, AI-assisted adaptation; inherits
R04 / nmindui V2 (Apache-2.0).
"""

import math

import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy


class Team3AdaptiveEmptyConfirmPolicy(Team3FlowPreservingPressurePolicy):
    """Apply adaptive morning empty-day confirmation on R04."""

    name = "team3_empty_confirm_r09"

    EMPTY_TAIL_ALPHA = 1e-4
    EMPTY_STEP_ARRIVAL_P = 1.0 / 36.0
    EMPTY_MIN_CONFIRM_STEPS = 3
    EMPTY_SAFETY_MARGIN_STEPS = 2
    EMPTY_MAX_CONFIRM_STEPS = 12
    EMPTY_MIN_OCCUPIED_DAYS = 1

    def __init__(self, building_meta_data, action_spec=None, *, empty_confirm_enabled=True):
        self.empty_confirm_enabled = bool(empty_confirm_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.empty_occupied_days = 0
        self.empty_day_had_occupants = False
        self.empty_day_first_arrival_h = None
        self.empty_latest_first_arrival_h = 0.0
        self.empty_prev_now = False
        self.empty_early_confirmed_today = False
        self.empty_early_confirm_steps = 0
        self.empty_false_confirm_recoveries = 0
        self.empty_last_confirm_h = float(self.EMPTY_CONFIRM_HOURS)

    def _finalize_day(self):
        if self.empty_day_had_occupants:
            self.empty_occupied_days += 1
            if self.empty_day_first_arrival_h is not None:
                self.empty_latest_first_arrival_h = max(
                    self.empty_latest_first_arrival_h,
                    float(self.empty_day_first_arrival_h),
                )
        self.empty_day_had_occupants = False
        self.empty_day_first_arrival_h = None
        self.empty_early_confirmed_today = False

    def _adaptive_confirm_hours(self) -> float:
        if (
            not self.empty_confirm_enabled
            or self.count_col is None
            or self.sense_dead
            or self.empty_occupied_days < self.EMPTY_MIN_OCCUPIED_DAYS
            or self.peak <= 0.0
        ):
            return float(self.EMPTY_CONFIRM_HOURS)
        denom = -math.log(1.0 - self.EMPTY_STEP_ARRIVAL_P) * float(self.peak)
        m_stat = int(math.ceil(math.log(1.0 / self.EMPTY_TAIL_ALPHA) / max(denom, 1e-12)))
        latest_steps = int(math.ceil(self.empty_latest_first_arrival_h * 12.0 - 1e-9))
        m_safe = max(self.EMPTY_MIN_CONFIRM_STEPS, latest_steps + self.EMPTY_SAFETY_MARGIN_STEPS)
        steps = min(self.EMPTY_MAX_CONFIRM_STEPS, max(m_stat, m_safe))
        return steps / 12.0

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        if not self.empty_confirm_enabled:
            return low, high, now, engaged

        if self.empty_prev_now and not now:
            self._finalize_day()
        elif not self.empty_prev_now and now:
            self.empty_day_had_occupants = False
            self.empty_day_first_arrival_h = None
            self.empty_early_confirmed_today = False
        self.empty_prev_now = bool(now)

        if not now or self.count_col is None:
            return low, high, now, engaged

        count = float(obs[self.count_col])
        valid_count = np.isfinite(count) and count >= -0.5 and abs(count - round(count)) <= 1e-6
        if not valid_count:
            return low, high, now, engaged

        count = float(round(count))
        elapsed = (hour - self.day_start) % 24.0
        if count > 0.0:
            if not self.empty_day_had_occupants:
                self.empty_day_had_occupants = True
                self.empty_day_first_arrival_h = elapsed
                if self.empty_early_confirmed_today:
                    self.empty_false_confirm_recoveries += 1
            return low, high, now, engaged

        confirm_h = self._adaptive_confirm_hours()
        self.empty_last_confirm_h = confirm_h
        if (
            engaged
            and not self.empty_day_had_occupants
            and not self.sense_dead
            and confirm_h < self.EMPTY_CONFIRM_HOURS - 1e-9
            and elapsed + 1e-6 >= confirm_h
        ):
            self.empty_early_confirmed_today = True
            self.empty_early_confirm_steps += 1
            idle_low = np.full(self.nz, self.comfort[0] - self.SETBACK_COLD)
            idle_high = np.full(self.nz, self.comfort[1] + self.SETBACK_WARM)
            return idle_low, idle_high, now, False
        return low, high, now, engaged

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            "empty_occupied_days": self.empty_occupied_days,
            "empty_latest_first_arrival_h": float(self.empty_latest_first_arrival_h),
            "empty_last_confirm_h": float(self.empty_last_confirm_h),
            "empty_early_confirm_steps": self.empty_early_confirm_steps,
            "empty_false_confirm_recoveries": self.empty_false_confirm_recoveries,
        }
