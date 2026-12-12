"""R29C. Receding thermal reachability after prolonged vacancy. AI-assisted."""

import numpy as np

from .recovery_mpc import Team3RecoveryPolicy


def delayed_ceiling(air, mass, gain, tie, load, conductance, hot, beta, steps):
    """Coast one tick then apply maximum useful discharge until the deadline."""
    air = (air + gain*(tie*mass + load))/(1. + gain*tie)
    mass = mass + beta*(air-mass)
    fixed = gain*(conductance*hot + load)
    denom = 1. + gain*(conductance+tie)
    for _ in range(steps-1):
        air = (air + gain*tie*mass + fixed)/denom
        mass = mass + beta*(air-mass)
    return air


class Team3CapacityPolicy(Team3RecoveryPolicy):
    name = "team3_capacity_envelope_r29c"

    def __init__(self, meta, action_spec=None, *, capacity_enabled=True):
        self.capacity_enabled = capacity_enabled
        super().__init__(meta, action_spec)

    def reset(self):
        super().reset()
        self.empty_ticks = self.deadline = 0
        self.capacity_checks = self.capacity_calls = self.early_calls = 0
        self.capacity_rooms = 0

    def _targets(self, obs, estimate, hour, day):
        targets = super()._targets(obs, estimate, hour, day)
        self.deadline = 0
        if (not self.capacity_enabled or self.count_col is None or obs[self.count_col] != 0
                or self.now_col is None or self.sense_dead):
            self.empty_ticks = 0
            return targets
        self.empty_ticks += 1
        if (self.empty_ticks < 288 or obs[self.now_col] != 0 or day is None
                or self.water_col is None or not np.isfinite(obs[self.water_col])
                or not np.isfinite(obs[self.temp_col]).all()
                or not np.isfinite(hour) or "hod_sin_000" not in self.col or "hod_cos_000" not in self.col):
            return targets
        steps = round(self._hours_to_start(hour, day)*12)
        if 4 < steps <= 2*self.LEAD_MAX_HOURS*12:
            self.deadline = steps-3
            self.capacity_weather = {a for a, col in enumerate(self.outside_col)
                                     if col is not None and np.isfinite(obs[col])}
            self.capacity_flow = np.zeros(self.nz, dtype=bool)
            known = self.flow_col >= 0
            flow = obs[self.flow_col[known]]
            self.capacity_flow[known] = np.isfinite(flow) & (flow > .01) & (flow < 100.)
        return targets

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        args = (group, temp, low, high, load, mass, outside, water, max_flow, engaged)
        key = int(group[0])
        if (not self.deadline or self.zone_ahu[key] not in self.capacity_weather
                or outside >= self.comfort[0] or water < self.DISCHARGE_LIMIT):
            return super()._dispatch(*args)

        # Estimate future coil capacity with warm return and boosted water.
        # Lower actual water temperature still limits the issued plan.
        goal = self.comfort[0] + self.BASE_MARGIN
        supply = self.RECIRCULATION_CAP*goal + (1.-self.RECIRCULATION_CAP)*outside
        coil = self.COIL_WK*np.sqrt(20.)*(self.HOT_WATER_BOOST-supply)
        best_flow = np.minimum(self.AIR_WK*max_flow, coil/(self.DISCHARGE_LIMIT-supply))
        self.capacity_checks += 1
        ceiling = delayed_ceiling(temp, mass, self.gain[group], self.coupling[group], load,
                                  best_flow, self.DISCHARGE_LIMIT, self.MASS_RATE, self.deadline)
        critical = (ceiling < goal) & (temp < goal) & self.capacity_flow[group]
        if not critical.any():
            return super()._dispatch(*args)
        # Avoid adding a cold draft below the passive trajectory in adjacent rooms.
        gain, tie = self.gain[group], self.coupling[group]
        passive = (temp+gain*(tie*mass+load))/(1.+gain*tie)
        other = low if engaged else np.minimum(high, passive)
        request = np.where(critical, np.maximum(goal, low), other)
        plan = self._base_plan(group, temp, request, high, load, mass, outside, water, max_flow, True)
        if not plan["run"] or not np.any(plan["coil"][critical] > 1.):
            return super()._dispatch(*args)
        if not engaged:
            predicted = self._predict(group, temp, mass, load, plan)
            if not np.all(predicted[~critical] >= other[~critical]-1e-7):
                return super()._dispatch(*args)
        self.started.add(key)
        self.capacity_calls += 1
        self.early_calls += int(not engaged)
        self.capacity_rooms += int(critical.sum())
        return self._trim_selected_plan(plan, max_flow)

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), "capacity_checks": self.capacity_checks,
                "capacity_calls": self.capacity_calls, "early_calls": self.early_calls,
                "capacity_room_steps": self.capacity_rooms}
