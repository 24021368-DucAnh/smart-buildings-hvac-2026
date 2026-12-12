"""R27. Learned morning priorities and inverse slab recovery on R20, AI-assisted."""

import numpy as np

from .earned_margin import Team3EarnedMarginPolicy


def latest_ramp(air, mass, target, required_mass, steps, rate):
    """Longest linear air ramp meeting the slab target, with three spare ticks. Zero means infeasible."""
    durations = np.arange(1, steps-2)
    ticks = np.arange(1, steps+1)
    residual = np.maximum(0., 1.-ticks[:, None]/durations)
    weights = (rate*(1.-rate)**(steps-ticks)) @ residual
    end = (target + (mass-target)*(1.-rate)**steps
           + weights[:, None]*(air-target))
    return np.where(end >= required_mass, durations[:, None], 0).max(axis=0)


class Team3StoragePolicy(Team3EarnedMarginPolicy):
    name = "team3_storage_reachability_r27"
    MORNING_TICKS = 36

    def __init__(self, building_meta_data, action_spec=None, *, storage_enabled=True):
        self.storage_enabled = storage_enabled
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.history_gap = np.zeros(self.nz)
        self.morning_gap = np.zeros(self.nz)
        self.next_tick = self.history_days = 0
        self.arrived = False
        self.storage_steps = self.advanced_zones = 0
        self.storage_checks = self.urgent_zones = 0

    def _observe_morning(self, hour, now, count, valid):
        tick = round((hour-self.day_start)*12)
        if tick == 0:
            self.next_tick = 0
            self.morning_gap.fill(0.)
            self.arrived = False
        if not (now and valid and 0 <= tick < self.MORNING_TICKS and tick == self.next_tick):
            self.next_tick = -1
            return
        self.arrived |= bool(count > 0)
        self.morning_gap += np.maximum(self.comfort[0]-self.seen, 0.)
        self.next_tick += 1
        if self.next_tick == self.MORNING_TICKS and self.arrived:
            self.history_days += 1
            self.history_gap += self.morning_gap

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        if (not self.storage_enabled or self.now_col is None or self.count_col is None
                or self.seen is None or day is None or not np.isfinite(hour)
                or "hod_sin_000" not in self.col or "hod_cos_000" not in self.col):
            return low, high, now, engaged
        count = obs[self.count_col]
        valid = (np.isfinite(obs[self.temp_col]).all() and np.isfinite(count)
                 and count >= 0 and abs(count-round(count)) < 1e-6 and obs[self.now_col] in (0., 1.))
        self._observe_morning(hour, now, count, valid)
        if (not valid or now or not engaged or count != 0 or self.history_days < 3
                or self.mass is None or self.water_col is None or not np.isfinite(obs[self.water_col])):
            return low, high, now, engaged
        steps = round(self._hours_to_start(hour, day)*12)
        if not 4 < steps <= round(self.LEAD_MAX_HOURS*12):
            return low, high, now, engaged

        # Only consider rooms that have actually struggled in previous mornings.
        rank = np.argsort(-self.history_gap, kind='stable')[:(self.nz+9)//10]
        idx = rank[(self.history_gap[rank] > 0.) & (self.flow_col[rank] >= 0)]
        flow = obs[self.flow_col[idx]]
        usable = np.isfinite(flow) & (flow > .01) & (flow < 100.)
        idx, flow = idx[usable], flow[usable]
        if not len(idx):
            return low, high, now, engaged
        water = self._kelvin(obs[self.water_col], "supply_water_temperature_sensor", 0.)
        if water < self.DISCHARGE_LIMIT:
            return low, high, now, engaged

        target = self.comfort[0]+np.clip(self.BASE_MARGIN+self.MARGIN_SIGMA*self.noise[idx],
                                        self.BASE_MARGIN, self.MAX_MARGIN)
        air = estimate[idx]
        mass = self.mass[idx]+self.MASS_RATE*(air-self.mass[idx])
        # Optimistic peak heat. If even this cannot sustain the air target,
        # the room needs more energy stored before the scheduled period.
        peak = self.AIR_WK*flow*np.maximum(self.DISCHARGE_LIMIT-target, 0.)
        required = target-(peak+self._mode_load(True)[idx])/self.coupling[idx]
        duration = latest_ramp(air, mass, target, required, steps, self.MASS_RATE)
        selected = (air < target) & (duration < steps-3) & (target < high[idx])
        self.storage_checks += 1
        if selected.any():
            rooms = idx[selected]
            # No feasible ramp: request the buffered air target immediately.
            urgent = duration[selected] == 0
            self.urgent_zones += int(urgent.sum())
            horizon = np.where(urgent, 1, duration[selected])
            adjusted = air[selected]+(target[selected]-air[selected])/horizon
            low = low.copy()
            low[rooms] = np.maximum(low[rooms], adjusted)
            self.storage_steps += 1
            self.advanced_zones += len(rooms)
        return low, high, now, engaged

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(), 'history_days': self.history_days,
                'storage_checks': self.storage_checks, 'storage_steps': self.storage_steps,
                'advanced_zone_steps': self.advanced_zones, 'urgent_zone_steps': self.urgent_zones}
