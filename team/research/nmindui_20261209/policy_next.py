"""R03 research: candidate-consistent return-air scoring, AI-assisted adaptation.

Candidate generation is inherited verbatim in substance from nmindui V2.
Only the evaluation of each generated operating point changes. See R03_DESIGN.md.
"""
import math
import numpy as np

from .policy import Team3HeatBalancePolicy


class Team3ReturnMixPolicy(Team3HeatBalancePolicy):
    name = 'team3_return_mix_r03'

    def __init__(self, building_meta_data, action_spec=None, *, consistent_return=True):
        self.consistent_return = bool(consistent_return)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.rescore_calls = 0
        self.rank_changes = 0

    def _score(self, group, temp, conductance, low, high, load, mass, outside, water):
        gain, tie = self.gain[group], self.coupling[group]
        pull = load + tie*mass
        need_low = (low-temp)/gain + tie*low-pull
        air = conductance.sum(axis=1)
        back = (conductance*temp[None, :]).sum(axis=1)/np.maximum(air, 1e-9)
        mixed = self.grid_r*back+(1.0-self.grid_r)*outside
        supply = np.minimum(self.grid_s, mixed)[:, None]
        hot = min(self.DISCHARGE_LIMIT, water)
        water_cap = self.COIL_WK*math.sqrt(20.0)*np.maximum(water-supply, 0.0)
        coil = np.clip(need_low[None, :]+conductance*(low[None, :]-supply), 0.0,
                       np.minimum(conductance*np.maximum(hot-supply, 0.0), water_cap))
        after = (temp[None, :]+gain[None, :]*(coil+conductance*supply+pull[None, :]))/(
                    1.0+gain[None, :]*(conductance+tie[None, :]))
        miss = np.maximum(low[None, :]-after, 0.0)+np.maximum(after-high[None, :], 0.0)
        fan = air/self.AIR_WK*np.maximum(self.grid_p, self.PRESSURE_FLOOR)/self.FAN_EFFICIENCY*(2.0-self.grid_r)
        chiller = air*np.maximum(mixed-supply[:, 0], 0.0)/self.COOLING_COP
        cost = self.ELECTRIC_WEIGHT*(fan+chiller)+coil.sum(axis=1)+self.COMFORT_W_PER_K*miss.sum(axis=1)
        return {'return': back, 'mixed': mixed, 'supply': supply, 'coil': coil,
                'after': after, 'miss': miss, 'fan': fan, 'chiller': chiller, 'cost': cost}

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        if not self.consistent_return:
            return super()._dispatch(group, temp, low, high, load, mass, outside, water, max_flow, engaged)
        gain, tie = self.gain[group], self.coupling[group]
        pull = load+tie*mass
        need_low = (low-temp)/gain+tie*low-pull
        need_high = (high-temp)/gain+tie*high-pull
        floating = (temp+gain*pull)/(1.0+gain*tie)
        miss_off = np.maximum(low-floating, 0.0)+np.maximum(floating-high, 0.0)
        cost_off = self.COMFORT_W_PER_K*float(miss_off.sum())
        off = {'run': 0, 'pressure': 0.0, 'setpoint': 305.0, 'recirc': self.RECIRCULATION_CAP,
               'damper': np.full(group.size, self.DAMPER_FLOOR), 'conductance': np.zeros(group.size),
               'supply': np.full(group.size, outside), 'coil': np.zeros(group.size), 'miss': float(miss_off.sum())}
        if cost_off <= 0.0 or not engaged:
            return off
        # Original proposal generation; all 360 candidate damper vectors stay fixed.
        weights = self.last_flow[group]
        back = float(np.sum(weights*temp)/max(np.sum(weights), 1e-9))
        p, s, r = self.grid_p, self.grid_s, self.grid_r
        mixed = r*back+(1.0-r)*outside
        supply = np.minimum(s, mixed)[:, None]
        full = self.AIR_WK*max_flow[None, :]*np.sqrt(p/self.DESIGN_PRESSURE)[:, None]
        least = self.DAMPER_FLOOR*full
        hot = min(self.DISCHARGE_LIMIT, water)
        lo, hi = low[None, :], high[None, :]
        nl, nh = need_low[None, :], need_high[None, :]
        heat = least*(supply-lo) < nl
        span = np.maximum(hot-lo, 0.5)
        water_cap = self.COIL_WK*math.sqrt(20.0)*np.maximum(water-supply, 0.0)
        useful = np.maximum(least, water_cap/np.maximum(hot-supply, 0.5))
        g_heat = np.clip(np.maximum(least, nl/span), least, np.minimum(full, useful))
        warm_air = supply > lo+0.5
        g_warm = np.clip(nl/np.maximum(supply-lo, 0.5), least, full)
        g_heat = np.where(warm_air, g_warm, g_heat)
        old_coil = np.clip(nl+g_heat*(lo-supply), 0.0,
                           np.minimum(g_heat*np.maximum(hot-supply, 0.0), water_cap))
        cool = least*(supply-hi) > nh
        g_cool = np.where(supply < hi-0.3, np.clip(-nh/np.maximum(hi-supply, 0.3), least, full),
                          np.where(supply < temp[None, :], full, least))
        conductance = np.where(heat, g_heat, np.where(cool, g_cool, least))
        # Diagnostic counter compares old vs new ranking for exactly these candidates.
        old_coil = np.where(heat, old_coil, 0.0)
        old_after = (temp[None, :]+gain[None, :]*(old_coil+conductance*supply+pull[None, :]))/(
                        1.0+gain[None, :]*(conductance+tie[None, :]))
        old_miss = np.maximum(lo-old_after, 0.0)+np.maximum(old_after-hi, 0.0)
        air = conductance.sum(axis=1)
        fan = air/self.AIR_WK*np.maximum(p, self.PRESSURE_FLOOR)/self.FAN_EFFICIENCY*(2.0-r)
        old_chiller = air*np.maximum(mixed-supply[:, 0], 0.0)/self.COOLING_COP
        old_cost = self.ELECTRIC_WEIGHT*(fan+old_chiller)+old_coil.sum(axis=1)+self.COMFORT_W_PER_K*old_miss.sum(axis=1)
        scored = self._score(group, temp, conductance, low, high, load, mass, outside, water)
        best, old_best = int(np.argmin(scored['cost'])), int(np.argmin(old_cost))
        self.rescore_calls += 1
        if best != old_best or bool(cost_off <= scored['cost'][best]) != bool(cost_off <= old_cost[old_best]):
            self.rank_changes += 1
        if cost_off <= scored['cost'][best]:
            return off
        return {'run': 1, 'pressure': float(p[best]), 'setpoint': float(s[best]), 'recirc': float(r[best]),
                'damper': np.clip(conductance[best]/np.maximum(full[best], 1e-9), self.DAMPER_FLOOR, 1.0),
                'conductance': conductance[best], 'supply': np.full(group.size, float(scored['supply'][best, 0])),
                'coil': scored['coil'][best], 'miss': float(scored['miss'][best].sum())}

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), 'rescore_calls': self.rescore_calls,
                'rank_changes': self.rank_changes}
