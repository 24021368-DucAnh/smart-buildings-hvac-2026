"""R26. Scenario MPC for preheat and occupied recovery on R20. AI-assisted."""

import numpy as np

from .deadline_start import Team3DeadlineStartPolicy
from .earned_margin import Team3EarnedMarginPolicy


class Team3RecoveryPolicy(Team3DeadlineStartPolicy, Team3EarnedMarginPolicy):
    name = "team3_recovery_mpc_r26"
    RECOVERY_STEPS = 36

    def reset(self):
        super().reset()
        self.zone_holds = self.split_calls = 0

    def _targets(self, obs, estimate, hour, day):
        targets = super()._targets(obs, estimate, hour, day)
        if self.start_steps and not np.isfinite(obs[self.temp_col]).all():
            self.start_steps = 0
        return targets

    def _schedule(self, group, temp, low, high, load, mass, outside, water, max_flow, base):
        n = self.start_steps
        noise = self.noise[group]
        margin = np.clip(self.BASE_MARGIN + self.MARGIN_SIGMA*noise,
                         self.BASE_MARGIN, self.MAX_MARGIN)
        goal, ceiling = self.comfort[0]+margin, self.comfort[1]-margin
        if (outside >= self.comfort[0] or water < self.DISCHARGE_LIMIT
                or np.any(temp > ceiling) or np.any(goal >= ceiling)):
            return None

        lead = np.maximum(self.LEAD_MIN_HOURS, self.LEAD_BASE_HOURS
                          + self.LEAD_HOURS_PER_K*np.maximum(goal-temp, 0.))
        slack = np.maximum(0, n+3-np.ceil(12*lead).astype(int))
        if not slack.any():
            return None
        # The first row is the immediate-start planning reference.
        delays = np.unique(np.stack([np.zeros_like(slack), np.full_like(slack, slack.min()),
                                     slack//2, slack]), axis=0)
        first = [base]
        for delay in delays[1:]:
            hold = delay > 0
            relaxed = np.where(hold, np.minimum(low, self.comfort[0]-self.SETBACK_COLD), low)
            first.append(self._base_plan(group, temp, relaxed, high, load, mass, outside,
                                         water, max_flow, not hold.all()))
        # Nominal and adverse load, with one-step innovations converted to watts.
        gain, tie = self.gain[group], self.coupling[group]
        stress = noise*(1./gain+tie)
        scenarios = np.stack([load, load-stress])
        demand = np.repeat(scenarios, len(delays), axis=0)
        delays = np.tile(delays, (2, 1))
        state = np.broadcast_to(temp, delays.shape)
        slab = np.broadcast_to(mass, delays.shape).copy()
        flow = np.broadcast_to(self.last_flow[group], delays.shape)
        controls = np.ones((len(delays), 5))
        controls[:, 3] = 0.
        energy = np.zeros(len(delays))
        feasible = np.ones(len(delays), dtype=bool)
        forecast_water = min(water, self.HOT_WATER_ACTIVE)
        other = self._other_pump(group, water)
        opening = n+3
        for t in range(opening+self.RECOVERY_STEPS):
            if t == 1:
                water = forecast_water
                other = self._other_pump(group, water)
            if t == opening:
                demand += self.mode_step[group]
            if t == 0:
                plan = {key: np.asarray([a[key] for a in first]*2)
                        for key in base if key != 'miss'}
                pump = np.any(plan['coil'] > 1., axis=1) | other[2]
                plan['coil'][~pump] = 0.
                controls[:, 4] = plan['run']
            else:
                ramp = np.minimum(goal, state+(goal-state)/max(1, n-t))
                waiting = delays > t
                low = np.where(waiting, np.minimum(ramp, self.comfort[0]-self.SETBACK_COLD), ramp)
                controls[:, 4] = ~waiting.all(axis=1)
                # Size pressure for this step's peak heating airflow, rather than
                # carrying peak preheat fan pressure into the recovery period.
                need = (low-state)/gain + tie*(low-slab) - demand
                fraction = need/(self.AIR_WK*max_flow*np.maximum(self.DISCHARGE_LIMIT-low, .5))
                ratio = np.clip(fraction.max(axis=1), 0., 1.)**2
                p = np.maximum(self.PRESSURE_FLOOR, self.DESIGN_PRESSURE*ratio)
                controls[:, 0] = np.log(p/self.PRESSURE_FLOOR)/np.log(self.DESIGN_PRESSURE/self.PRESSURE_FLOOR)
                plan = self._stage(group, state, slab, demand, low, ceiling, outside,
                                   water, max_flow, flow, controls, other)
            back = (state*flow).sum(axis=1)/np.maximum(flow.sum(axis=1), 1e-9)
            energy += self._energy(plan, back, outside, water, other)
            state = self._predict(group, state, slab, demand, plan)
            slab += self.MASS_RATE*(state-slab)
            flow = np.where(controls[:, 4, None] > 0, plan['conductance']/self.AIR_WK, flow)
            if t >= n-1:
                gap = self._gap(state, goal, ceiling).reshape(2, -1, len(group))
                feasible &= np.all(gap <= gap[:, :1]+1e-8, axis=2).ravel()
                if not feasible.reshape(2, -1).all(axis=0)[1:].any():
                    return None
        # Compare stored energy in each room to its own scenario reference.
        cost = energy.reshape(2, -1)
        for values, scale in ((state, 1./gain), (slab, tie/self.MASS_RATE)):
            values = values.reshape(2, -1, len(group))
            cost += (np.maximum(values[:, :1]-values, 0.)*scale).sum(axis=2)
        regret = np.max(cost-cost[:, :1], axis=0)
        valid = feasible.reshape(2, -1).all(axis=0) & np.isfinite(regret)
        best = np.argmin(np.where(valid, regret, np.inf))
        if valid[best] and regret[best] < -1e-6:
            return delays[best] > 0, first[best]
        return None

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        args = (group, temp, low, high, load, mass, outside, water, max_flow)
        base = self._base_plan(*args, engaged)
        key = int(group[0])
        if (self.start_steps > 1 and base['run'] and key not in self.started
                and np.any(base['coil'] > 1.) and self.zone_ahu[key] in self.valid_outdoor):
            self.start_checks += 1
            schedule = self._schedule(*args, base)
            if schedule is None:
                self.started.add(key)
            else:
                hold, plan = schedule
                if hold.all():
                    self.deferred += 1
                    return plan
                if plan['run'] and np.any(plan['coil'][hold] < base['coil'][hold]-1.):
                    self.split_calls += 1
                    self.zone_holds += int(hold.sum())
                    base = plan
        return self._trim_selected_plan(base, max_flow)

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), 'split_calls': self.split_calls,
                'zone_holds': self.zone_holds, 'recovery_changes': self.deferred+self.split_calls}
