"""R26: learn an AHU delay budget from occupied opening observations.
Team 3, AI-assisted. Inherits R24 and nmindui V2 (Apache-2.0).
"""
import numpy as np

from .deadline_start import Team3DeadlineStartPolicy


class Team3OpeningFeedbackPolicy(Team3DeadlineStartPolicy):
    name = "team3_opening_feedback_r26"

    def reset(self):
        super().reset()
        self.cap = np.full(self.na, -1, dtype=int)  # -1 means R24 remains unrestricted
        self.delays = np.zeros(self.na, dtype=int)
        self.cold_ticks = np.zeros(self.na, dtype=int)
        self.clean_ticks = np.zeros(self.na, dtype=int)
        self.in_day = False
        self.feedback_vetoes = self.feedback_debits = self.feedback_releases = 0

    def _targets(self, obs, estimate, hour, day):
        result = super()._targets(obs, estimate, hour, day)
        now = result[2]
        if self.in_day and not now:
            self.delays.fill(0)
            self.cold_ticks.fill(0)
            self.clean_ticks.fill(0)
        self.in_day = now
        tick = round((hour - self.day_start) * 12) if np.isfinite(hour) else -1
        if (not self.startup_enabled or not now or not 0 <= tick < 12
                or self.count_col is None or not np.isfinite(obs[self.count_col])
                or obs[self.count_col] <= 0 or self.seen is None):
            return result
        for a, group in enumerate(self.members):
            if not len(group) or not np.isfinite(obs[self.temp_col[group]]).all():
                continue
            if np.any(self.seen[group] < self.comfort[0]):
                self.cold_ticks[a] += 1
                if self.delays[a] > 0:
                    limit = max(0, self.delays[a] - self.cold_ticks[a])
                    if self.cap[a] < 0 or limit < self.cap[a]:
                        self.cap[a] = limit
                        self.feedback_debits += 1
            else:
                self.clean_ticks[a] += 1
                # Recover only after an entire observed, occupied, cold-free hour.
                if self.clean_ticks[a] == 12 and not self.cold_ticks[a] and self.cap[a] >= 0:
                    self.cap[a] += 1
                    self.feedback_releases += 1
        return result

    def _delay(self, group, temp, load, mass, outside, water, max_flow):
        a = self.zone_ahu[group[0]]
        delay = super()._delay(group, temp, load, mass, outside, water, max_flow)
        if delay and 0 <= self.cap[a] <= self.delays[a]:
            self.feedback_vetoes += 1
            return 0
        if delay:
            # R24 issues just one OFF even if the best prefix spans many ticks.
            self.delays[a] += 1
        return delay

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                "feedback_vetoes": self.feedback_vetoes,
                "feedback_debits": self.feedback_debits,
                "feedback_releases": self.feedback_releases}
