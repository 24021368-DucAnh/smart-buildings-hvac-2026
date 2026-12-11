"""R18 research: rearm R04 departure inference after an unlocalized return.

New AI-assisted Team 3 adaptation of R04; inherited nmindui Apache-2.0 source
and revision are recorded in PROVENANCE.json. No classifier/model retuning.
"""

from .pressure_trim import Team3FlowPreservingPressurePolicy


class Team3OccupancyRearmPolicy(Team3FlowPreservingPressurePolicy):
    """Invalidate old departure credits when the delayed return latches R04."""

    name = "team3_occupancy_rearm_r18"

    def __init__(
        self, building_meta_data, action_spec=None, *, occupancy_rearm_enabled=True,
        **kwargs,
    ):
        self.occupancy_rearm_enabled = bool(occupancy_rearm_enabled)
        super().__init__(building_meta_data, action_spec, **kwargs)

    def reset(self):
        super().reset()
        self.r18_decisions = 0
        self.r18_rearm_events = 0
        self.r18_discarded_departures = 0
        self.r18_released_zone_steps = 0
        self._r18_after_return = False

    def _sense(self, obs):
        previous, older = self.count_1, self.count_2
        was_leaving = self.leaving
        live = self.count_col is not None and not self.sense_dead
        try:
            result = super()._sense(obs)
        except Exception:
            self._r18_after_return = False
            raise
        if not self.occupancy_rearm_enabled:
            return result
        if not live or self.sense_dead:
            self._r18_after_return = False
            return result
        # Use precisely the parent's delayed transition, rather than the new
        # count against count_1. The parent remains the only sensor decoder.
        if self.count_1 == 0.0 and self.count_2 == 0.0:
            self._r18_after_return = False
        elif (previous is not None and older is not None and previous > older
              and was_leaving and self.day_off):
            self.r18_discarded_departures += int(self.departures.sum())
            self.departures[:] = 0
            self.released[:] = False
            self.day_off = False
            self.leaving = False
            self.r18_rearm_events += 1
            self._r18_after_return = True
        return result

    def _targets(self, obs, estimate, hour, day):
        before = self.stats["released_zone_steps"]
        result = super()._targets(obs, estimate, hour, day)
        if self.occupancy_rearm_enabled and self._r18_after_return:
            self.r18_released_zone_steps += int(self.stats["released_zone_steps"] - before)
        return result

    def _decide(self, obs):
        result = super()._decide(obs)
        if self.occupancy_rearm_enabled:
            self.r18_decisions += 1
        return result

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            "r18_flag_enabled": int(self.occupancy_rearm_enabled),
            "r18_zone_count": int(self.nz),
            "r18_decisions": int(self.r18_decisions),
            "r18_rearm_events": int(self.r18_rearm_events),
            "r18_discarded_departures": int(self.r18_discarded_departures),
            "r18_released_zone_steps": int(self.r18_released_zone_steps),
        }
