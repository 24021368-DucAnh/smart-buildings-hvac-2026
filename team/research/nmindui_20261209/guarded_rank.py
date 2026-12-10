"""Experimental R06: same-state, componentwise proxy guard around R04.

Adapted baseline-filter idea; not a safety or return-improvement guarantee.
Inherits nmindui/Team 3 thermal equations unchanged; Codex-assisted implementation.
"""
import numpy as np
from .rank_trim import Team3PostTrimRankingPolicy, _running_pressure_after_trim


class Team3ComponentGuardPolicy(Team3PostTrimRankingPolicy):
    name = "team3_component_guard_r06"
    INCREASE_KEYS = (
        "r06_max_fan_increase", "r06_max_chiller_increase",
        "r06_max_zone_coil_increase", "r06_max_zone_miss_increase",
    )
    GUARD_KEYS = (
        "r06_accepted", "r06_unrestricted_changes", "r06_rejected_proposals",
        "r06_off_kept", "r06_eligible_alternatives", *INCREASE_KEYS,
    )

    def __init__(self, building_meta_data, action_spec=None, *,
                 component_guard_enabled=True, pressure_trim_enabled=True):
        super().__init__(building_meta_data, action_spec,
                         ranking_trim_enabled=component_guard_enabled,
                         pressure_trim_enabled=pressure_trim_enabled)

    def reset(self):
        super().reset()
        for key in self.GUARD_KEYS:
            setattr(self, key, 0)

    def _rank_candidates(self, p, r, dampers, air, chiller, coil, miss, cost_off):
        def fan(pressure):
            return air / self.AIR_WK * pressure / self.FAN_EFFICIENCY * (2.0-r)

        def cost(fan_cost):
            return (self.ELECTRIC_WEIGHT*(fan_cost+chiller) + coil.sum(axis=1)
                    + self.COMFORT_W_PER_K*miss.sum(axis=1))

        native = cost(fan(np.maximum(p, self.PRESSURE_FLOOR)))
        i0 = int(np.argmin(native))
        baseline = None if cost_off <= native[i0] else i0
        post_fan = fan(_running_pressure_after_trim(p, dampers, self.PRESSURE_FLOOR))
        post_cost = cost(post_fan)
        unrestricted = int(np.argmin(post_cost))
        unrestricted = None if cost_off <= post_cost[unrestricted] else unrestricted
        self.rank_evaluations += 1
        self.r06_unrestricted_changes += int(unrestricted != baseline)
        if baseline is None:
            self.r06_off_kept += 1
            self.r06_rejected_proposals += int(unrestricted is not None)
            return None

        eligible = ((post_fan <= post_fan[i0]) & (chiller <= chiller[i0])
                    & np.all(coil <= coil[i0], axis=1)
                    & np.all(miss <= miss[i0], axis=1))
        self.r06_eligible_alternatives += int(np.count_nonzero(eligible))-1
        tie_floor = 1e-12*max(1.0, abs(float(post_cost[i0])))
        improving = eligible & (post_cost < post_cost[i0]-tie_floor)
        if unrestricted != baseline:
            permitted = unrestricted is not None and bool(improving[unrestricted])
            self.r06_rejected_proposals += int(not permitted)
        if not np.any(improving):
            return i0
        best = int(np.argmin(np.where(improving, post_cost, np.inf)))
        self.rank_changed += 1
        self.r06_accepted += 1
        increases = (post_fan[best]-post_fan[i0], chiller[best]-chiller[i0],
                     np.max(coil[best]-coil[i0]), np.max(miss[best]-miss[i0]))
        for key, increase in zip(self.INCREASE_KEYS, increases):
            setattr(self, key, max(getattr(self, key), float(increase)))
        return best

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                **{key: getattr(self, key) for key in self.GUARD_KEYS}}
