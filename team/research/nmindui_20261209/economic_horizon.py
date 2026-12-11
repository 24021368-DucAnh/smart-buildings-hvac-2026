"""R22: continuous, receding-horizon AHU planning on the R04 learned model.

Heat-balance/zone feasibility equations inherit nmindui V2 (Apache-2.0).
CEM planning is newly AI-assisted NumPy code; research sources and limits are
in R22_RESEARCH.md. Predictions do not advance the real online learner.
"""

import math

import numpy as np

from .policy import Team3HeatBalancePolicy
from .pressure_trim import Team3FlowPreservingPressurePolicy


class Team3EconomicHorizonPolicy(Team3FlowPreservingPressurePolicy):
    name = 'team3_economic_horizon_r22'
    HORIZON = 12
    BLOCK = 4
    SAMPLES = 32
    ITERATIONS = 3
    ELITES = 4

    def __init__(self, meta, action_spec=None, *, horizon_enabled=True):
        self.horizon_enabled = bool(horizon_enabled)
        super().__init__(meta, action_spec)

    def reset(self):
        super().reset()
        self.horizon_active = False
        self.horizon_rng = np.random.default_rng(0)
        self.horizon_warm = {}
        self.horizon_evaluations = 0
        self.horizon_selected = 0
        self.horizon_predicted_saved_W_steps = 0.

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        self.horizon_active = bool(now and engaged
            and (hour-self.day_start) % 24. >= 1.
            and (self.day_end-hour) % 24. >= self.HORIZON/12.)
        return low, high, now, engaged

    def _other_pump(self, group, water):
        if not self.applied:
            return 0., 0., False
        heat, supply = self.applied[-1][2], self.applied[-1][1]
        other = np.ones(self.nz, dtype=bool)
        other[group] = False
        want = heat[other]/(self.COIL_WK*np.maximum(water-supply[other], 1.))
        return float(want.sum()), float(want.max(initial=0.)), bool(np.any(heat[other] > 1.))

    def _predict(self, group, temp, mass, load, plan):
        gain, tie = self.gain[group], self.coupling[group]
        return (temp+gain*(plan['coil']+plan['conductance']*plan['supply']+tie*mass+load))/(
            1.+gain*(plan['conductance']+tie))

    def _energy(self, plan, back, outside, water, other, step=0):
        air = plan['conductance'].sum(axis=1)
        pressure = np.maximum(self.PRESSURE_FLOOR,
                              plan['pressure']*plan['damper'].max(axis=1)**2)
        fan = air/self.AIR_WK*pressure/self.FAN_EFFICIENCY*(2.-plan['recirc'])
        mixed = plan['recirc']*back+(1.-plan['recirc'])*outside
        chiller = air*np.maximum(mixed-plan['supply'][:, 0], 0.)/self.COOLING_COP
        want = plan['coil']/(self.COIL_WK*np.maximum(water-plan['supply'], 1.))
        other_sum, other_max, other_on = other
        pump_pressure = np.minimum(20., 1.03*np.maximum(want.max(axis=1), other_max)**2)
        pump_pressure = np.where(np.any(plan['coil'] > 1., axis=1) | other_on, pump_pressure, 0.)
        volume = (want.sum(axis=1)+other_sum)*self.COIL_WK/(4180.*1000.)
        other_pressure = min(20., 1.03*other_max**2) if other_on else 0.
        pump = np.maximum(0., 1e5/0.98*(pump_pressure*volume
                       - other_pressure*other_sum*self.COIL_WK/(4180.*1000.)))
        return self.ELECTRIC_WEIGHT*(fan+chiller+pump)+plan['coil'].sum(axis=1)

    @staticmethod
    def _gap(temp, low, high):
        return np.maximum(low-temp, 0.)+np.maximum(temp-high, 0.)

    def _stage(self, group, temp, mass, load, low, high, outside, water,
               max_flow, previous_flow, controls, other, step=0):
        p = self.PRESSURE_FLOOR*np.exp(math.log(self.DESIGN_PRESSURE/self.PRESSURE_FLOOR)*controls[:, 0])
        s, r = 285.+20.*controls[:, 1], self.RECIRCULATION_CAP*controls[:, 2]
        eligible = (low >= self.comfort[0]) & (high <= self.comfort[1])
        reserve = controls[:, 3, None]*(high-low)*eligible
        lo, hi = low+reserve, high-reserve
        gain, tie = self.gain[group], self.coupling[group]
        pull = load+tie*mass
        nl, nh = (lo-temp)/gain+tie*lo-pull, (hi-temp)/gain+tie*hi-pull
        back = (previous_flow*temp).sum(axis=1)/np.maximum(previous_flow.sum(axis=1), 1e-9)
        mixed = r*back+(1.-r)*outside
        supply = np.minimum(s, mixed)[:, None]
        full = self.AIR_WK*max_flow*np.sqrt(p/self.DESIGN_PRESSURE)[:, None]
        least = self.DAMPER_FLOOR*full
        hot = min(self.DISCHARGE_LIMIT, water)
        water_cap = self.COIL_WK*math.sqrt(20.)*np.maximum(water-supply, 0.)
        useful = np.maximum(least, water_cap/np.maximum(hot-supply, .5))
        heating = least*(supply-lo) < nl
        g_heat = np.clip(np.maximum(least, nl/np.maximum(hot-lo, .5)),
                         least, np.minimum(full, useful))
        g_heat = np.where(supply > lo+.5,
                         np.clip(nl/np.maximum(supply-lo, .5), least, full), g_heat)
        coil = np.clip(nl+g_heat*(lo-supply), 0.,
                       np.minimum(g_heat*np.maximum(hot-supply, 0.), water_cap))
        cooling = least*(supply-hi) > nh
        g_cool = np.where(supply < hi-.3,
                         np.clip(-nh/np.maximum(hi-supply, .3), least, full),
                         np.where(supply < temp, full, least))
        conductance = np.where(heating, g_heat, np.where(cooling, g_cool, least))
        coil = np.where(heating, coil, 0.)
        # The inherited pump stays OFF when no coil requests more than one watt.
        coil = np.where((np.any(coil > 1., axis=1) | other[2])[:, None], coil, 0.)
        plan = {'run': np.ones(len(p), dtype=int), 'pressure': p, 'setpoint': s, 'recirc': r,
                'damper': np.clip(conductance/np.maximum(full, 1e-9), self.DAMPER_FLOOR, 1.),
                'conductance': conductance, 'supply': np.broadcast_to(supply, temp.shape), 'coil': coil}
        if controls.shape[1] > 4:
            # Explicit mode is scored over the whole trajectory by the MPC.
            run = controls[:, 4] >= .5
        else:
            after = self._predict(group, temp, mass, load, plan)
            floating = (temp+gain*pull)/(1.+gain*tie)
            energy = self._energy(plan, back, outside, water, other, step=step)
            on = energy+self._comfort_cost(group, after, lo, hi, step)
            off = self._comfort_cost(group, floating, lo, hi, step)
            run = on < off
        for key in ('conductance', 'coil'):
            plan[key] = np.where(run[:, None], plan[key], 0.)
        plan['supply'] = np.where(run[:, None], plan['supply'], outside)
        plan['damper'] = np.where(run[:, None], plan['damper'], self.DAMPER_FLOOR)
        plan['run'] = run.astype(int)
        plan['pressure'] = np.where(run, p, 0.)
        plan['setpoint'] = np.where(run, s, 305.)
        plan['recirc'] = np.where(run, r, self.RECIRCULATION_CAP)
        return plan

    def _rollout(self, group, temp, low, high, load, mass, outside, water,
                 max_flow, profiles, *, first_override=None):
        count = len(profiles)
        state = np.broadcast_to(temp, (count, len(group))).copy()
        slab = np.broadcast_to(mass, state.shape).copy()
        flow = np.broadcast_to(self.last_flow[group], state.shape).copy()
        other = self._other_pump(group, water)
        costs = np.zeros(count)
        first = first_temp = None
        for step in range(self.HORIZON):
            plan = self._stage(group, state, slab, load, low, high, outside, water,
                               max_flow, flow, profiles[:, step], other, step=step)
            if step == 0 and first_override is not None:
                plan = {key: np.array([value]) for key, value in first_override.items() if key != 'miss'}
                if not (np.any(plan['coil'] > 1.) or other[2]):
                    plan['coil'] = np.zeros_like(plan['coil'])
            back = (flow*state).sum(axis=1)/np.maximum(flow.sum(axis=1), 1e-9)
            costs += self._energy(plan, back, outside, water, other, step=step)
            state = self._predict(group, state, slab, load, plan)
            costs += self._comfort_cost(group, state, low, high, step)
            slab += self.MASS_RATE*(state-slab)
            moving = plan['conductance']/self.AIR_WK
            flow = np.where(np.any(moving > 0., axis=1)[:, None], np.maximum(moving, 1e-3), flow)
            if step == 0:
                first, first_temp = plan, state.copy()
        return costs, first, first_temp, state, slab

    def _admissible(self, group, temp, low, high, load, mass, result, reference):
        eligible = (low >= self.comfort[0]) & (high <= self.comfort[1])
        lower = np.where(eligible, self.comfort[0], low)
        upper = np.where(eligible, self.comfort[1], high)
        allowed = np.isfinite(result[0])
        for sign in (-1., 0., 1.):
            uncertainty = sign*self.noise[group]
            allowed &= np.all(self._gap(result[2]+uncertainty, lower, upper)
                       <= self._gap(reference[2]+uncertainty, lower, upper)+1e-8, axis=1)
        allowed &= np.all(self._gap(result[3], lower, upper)
                   <= self._gap(reference[3], lower, upper)+1e-8, axis=1)
        return allowed

    def _terminal_debt(self, group, temp, low, high, load, mass, result, reference):
        gain, tie = self.gain[group], self.coupling[group]
        floating = (temp+gain*(load+tie*mass))/(1.+gain*tie)
        direction = np.where(floating <= temp, 1., -1.)
        eligible = (low >= self.comfort[0]) & (high <= self.comfort[1])
        air = np.maximum(direction*(reference[3]-result[3]), 0.)/gain
        slab = tie/self.MASS_RATE*np.maximum(direction*(reference[4]-result[4]), 0.)
        fuel = np.where(direction > 0., 1., self.ELECTRIC_WEIGHT/self.COOLING_COP)
        # C_air/dt=1/gain and C_mass/dt=coupling/MASS_RATE in this model.
        return ((air+slab)*fuel*eligible).sum(axis=1)

    def _comfort_cost(self, group, state, low, high, step):
        return self.COMFORT_W_PER_K*self._gap(state, low, high).sum(axis=1)

    def _base_plan(self, *args):
        return Team3HeatBalancePolicy._dispatch(self, *args)

    def _seed_controls(self, base):
        return np.array([math.log(max(base['pressure'], self.PRESSURE_FLOOR)/self.PRESSURE_FLOOR)
                         /math.log(self.DESIGN_PRESSURE/self.PRESSURE_FLOOR),
                         (base['setpoint']-285.)/20., base['recirc']/self.RECIRCULATION_CAP, 0.])

    def _sample_controls(self, mean, std):
        upper = np.ones(mean.shape[-1])
        upper[3] = .5
        return np.clip(self.horizon_rng.normal(mean, std, (self.SAMPLES, *mean.shape)), 0., upper)

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        args = (group, temp, low, high, load, mass, outside, water, max_flow, engaged)
        if not self.horizon_enabled or not self.horizon_active or not engaged:
            return super()._dispatch(*args)
        base = self._base_plan(*args)
        seed = self._seed_controls(base)
        dimensions = len(seed)
        profile = np.broadcast_to(seed, (self.HORIZON, dimensions)).copy()
        inputs = (group, temp, low, high, load, mass, outside, water, max_flow)
        reference = self._rollout(*inputs, profile[None], first_override=base)
        if reference[0][0] <= 0.:
            return self._trim_selected_plan(base, max_flow)
        self.horizon_evaluations += 1
        key = tuple(int(z) for z in group)
        previous = self.horizon_warm.get(key, profile)
        if previous.shape != profile.shape:
            previous = profile
        shifted = np.concatenate((previous[1:], previous[-1:]), axis=0)
        blocks = self.HORIZON//self.BLOCK
        mean = shifted.reshape(blocks, self.BLOCK, dimensions).mean(axis=1)
        std = np.full_like(mean, .25)
        best_cost, selected, best_profile = reference[0][0], base, profile
        for _ in range(self.ITERATIONS):
            samples = self._sample_controls(mean, std)
            candidates = np.repeat(samples, self.BLOCK, axis=1)
            candidates[0], candidates[1] = profile, shifted
            result = self._rollout(*inputs, candidates)
            score = np.where(self._admissible(group, temp, low, high, load, mass, result, reference),
                             result[0]+self._terminal_debt(group, temp, low, high, load, mass, result, reference), np.inf)
            index = int(np.argmin(score))
            if score[index]+1e-7 < best_cost:
                best_cost = float(score[index])
                selected = {name: value[index].copy() for name, value in result[1].items()}
                best_profile = candidates[index].copy()
            elite_indices = np.argsort(score)[:self.ELITES]
            elite_indices = elite_indices[np.isfinite(score[elite_indices])]
            if not len(elite_indices):
                break
            elite = candidates[elite_indices].reshape(-1, blocks, self.BLOCK, dimensions).mean(axis=2)
            mean = .25*mean+.75*elite.mean(axis=0)
            std = np.maximum(.025, .25*std+.75*elite.std(axis=0))
        self.horizon_warm[key] = best_profile
        if selected is not base:
            self.horizon_selected += 1
            self.horizon_predicted_saved_W_steps += float(reference[0][0]-best_cost)
            first = self._predict(group, temp, mass, load, selected)
            selected['miss'] = float(self._gap(first, low, high).sum())
        return self._trim_selected_plan(selected, max_flow)

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                'horizon_evaluations': self.horizon_evaluations,
                'horizon_selected': self.horizon_selected,
                'horizon_predicted_saved_W_steps': self.horizon_predicted_saved_W_steps}
