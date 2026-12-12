"""R24 optimal start. AI-assisted, using R22 / nmindui V2 (Apache-2.0)."""

import numpy as np

from .economic_horizon import Team3EconomicHorizonPolicy


class Team3DeadlineStartPolicy(Team3EconomicHorizonPolicy):
    """Postpone an AHU's first heat call only while a cheaper recovery exists."""

    name = "team3_deadline_start_r24"

    def __init__(self, meta, action_spec=None, *, startup_enabled=True):
        self.startup_enabled = startup_enabled
        super().__init__(meta, action_spec, horizon_enabled=False)

    def reset(self):
        super().reset()
        self.start_steps = self.start_checks = self.deferred = 0
        self.started = set()
        self.valid_outdoor = set()

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        self.start_steps = 0
        if now or not engaged:
            self.started.clear()
        elif (self.startup_enabled and self.now_col is not None and obs[self.now_col] == 0
              and self.count_col is not None and obs[self.count_col] == 0
              and day is not None and "hod_sin_000" in self.col and "hod_cos_000" in self.col
              and self.water_col is not None and np.isfinite(obs[self.water_col])):
            # estimate already bridges the in-flight action. Keep R04's 3-step reserve once.
            self.valid_outdoor = {a for a, col in enumerate(self.outside_col)
                                  if col is not None and np.isfinite(obs[col])}
            self.start_steps = max(0, round(self._hours_to_start(hour, day)*12) - 3)
        return low, high, now, engaged

    def _delay(self, group, temp, load, mass, outside, water, max_flow):
        n = self.start_steps
        margin = np.clip(self.BASE_MARGIN + self.MARGIN_SIGMA*self.noise[group],
                         self.BASE_MARGIN, self.MAX_MARGIN)
        goal, ceiling = self.comfort[0]+margin, self.comfort[1]-margin
        if (np.any(temp > ceiling) or outside >= self.comfort[0]
                or water < self.DISCHARGE_LIMIT or np.any(goal >= ceiling)):
            return 0

        # Respect unscaled R04 lead for this AHU's coldest room, reserve included.
        gap = max(0., float(np.max(goal-temp)))
        lead = max(self.LEAD_MIN_HOURS, self.LEAD_BASE_HOURS+self.LEAD_HOURS_PER_K*gap)
        last_delay = n+3-int(np.ceil(12*lead))
        if last_delay < 1:
            return 0

        # Rows enumerate (OFF prefix length, fixed pressure). Each ON step
        # uses maximum recirculation and the warmest available supply.
        delays = np.repeat(np.arange(last_delay+1), len(self.PRESSURES))
        pressure = np.tile(self.PRESSURES, last_delay+1)
        controls = np.ones((len(delays), 5))
        controls[:, 0] = np.log(pressure/self.PRESSURE_FLOOR)/np.log(self.DESIGN_PRESSURE/self.PRESSURE_FLOOR)
        controls[:, 3] = 0.
        shape = (len(delays), len(group))
        state = np.broadcast_to(temp, shape)
        slab = np.broadcast_to(mass, shape).copy()
        flow = np.broadcast_to(self.last_flow[group], shape)
        energy = np.zeros(len(delays))
        # Never assume the tank will warm up during a delay.
        water = min(water, self.HOT_WATER_ACTIVE)
        other = self._other_pump(group, water)
        for t in range(n):
            controls[:, 4] = delays <= t
            ramp = np.minimum(goal, state+(goal-state)/(n-t))
            plan = self._stage(group, state, slab, load, ramp, ceiling, outside,
                               water, max_flow, flow, controls, other)
            back = (state*flow).sum(axis=1)/np.maximum(flow.sum(axis=1), 1e-9)
            energy += self._energy(plan, back, outside, water, other)
            state = self._predict(group, state, slab, load, plan)
            slab += self.MASS_RATE*(state-slab)
            flow = np.where(controls[:, 4, None] > 0, plan["conductance"]/self.AIR_WK, flow)

        # The zero-delay trajectory is a planning comparator, not a future R04 replay.
        feasible = np.all((state >= goal-1e-8) & (state <= ceiling+1e-8), axis=1)
        cost = np.where(feasible & np.isfinite(energy), energy, np.inf)
        anchor = np.argmin(cost[:len(self.PRESSURES)])
        if not np.isfinite(cost[anchor]):
            return 0
        # Price deferred air and slab heat in W-steps, including the mass time constant.
        debt = (np.maximum(state[anchor]-state, 0.)/self.gain[group]
                + self.coupling[group]/self.MASS_RATE*np.maximum(slab[anchor]-slab, 0.))
        score = cost + debt.sum(axis=1)
        best = np.argmin(score)
        return int(delays[best]) if score[best] < cost[anchor] else 0

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        args = (group, temp, low, high, load, mass, outside, water, max_flow)
        base = self._base_plan(*args, engaged)
        key = int(group[0])
        if self.start_steps and base["run"] and key not in self.started:
            if (self.start_steps > 1 and np.any(base["coil"] > 1.)
                    and self.zone_ahu[key] in self.valid_outdoor):
                self.start_checks += 1
                if self._delay(group, temp, load, mass, outside, water, max_flow):
                    self.deferred += 1
                    return self._base_plan(*args, False)
            self.started.add(key)
        return self._trim_selected_plan(base, max_flow)

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), "startup_checks": self.start_checks,
                "startup_deferred_ahu_steps": self.deferred}
