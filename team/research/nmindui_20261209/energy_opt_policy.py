"""Energy and carbon optimization layer on top of Team3HeatBalancePolicy (R01).

Preserves the inherited Apache-2.0 HeatBalanceDispatchPolicy observer,
closed-form dispatch physics, and occupancy-release safety gates from nmindui V2,
and adds five modular energy/carbon improvements without touching default
baselines or simulator code.
"""

import math
import numpy as np

from .policy import Team3HeatBalancePolicy


class Team3EnergyCarbonOptPolicy(Team3HeatBalancePolicy):
    """Energy- and carbon-optimized controller built on R01."""

    name = "team3_energy_carbon_opt"

    # Public PG&E commercial TOU tariff (cents/kWh) and marginal grid carbon (kg/MWh)
    # matching Smart Buildings ElectricityEnergyCost & NaturalGasEnergyCost.
    WEEKDAY_CENTS = (16.0,) * 6 + (18.0,) * 6 + (20.0,) * 7 + (16.0,) * 5
    WEEKEND_CENTS = (16.0,) * 24
    ELEC_CARBON_KG_MWH = (
        88.19666493, 87.79190866, 87.87607686, 87.83054163, 88.00279618, 88.19648183,
        89.70663283, 93.97947901, 98.85868291, 100.7853521, 101.3866866, 101.7795612,
        102.5919168, 103.4403736, 104.1380294, 104.7359292, 102.0714466, 97.04226176,
        93.57895651, 92.46355045, 91.72914657, 90.69209747, 89.76552213, 88.99950995,
    )
    C_ELEC_PER_AHU = 80000.0
    C_GAS_PER_AHU = 205000.0
    KWH_PER_MMBTU = 293.07107
    GAS_CO2_KG_MMBTU = 53.12
    GAS_USD_MMBTU = 7.55
    J_PER_KWH = 3.6e6

    ECO_PRESSURES = np.array([200.0, 340.0, 600.0, 1100.0, 2000.0])
    ECO_SETPOINTS = np.array([285.0, 287.0, 289.0, 291.0, 293.0, 295.0])

    OPT_BASE_MARGIN = 0.025
    OPT_MARGIN_SIGMA = 1.40
    OPT_MAX_MARGIN = 0.28
    OPT_RELEASE_COLD = 3.5
    OFF_HYST_FRAC = 0.72
    CW_HIGH_OCC = 24000.0
    CW_LOW_OCC = 34000.0
    EOD_WINDOW_HOURS = 0.67
    LOOP_STORAGE_J_PER_K = 6.27e6
    LOOP_DRAW_BASE_K = 318.0

    def __init__(
        self,
        building_meta_data,
        action_spec=None,
        *,
        enabled: bool = True,
        per_ahu_preheat: bool = True,
        adaptive_margin: bool = True,
        off_hysteresis: bool = True,
        exact_tou_dispatch: bool = True,
        eod_boiler_cutoff: bool = True,
    ):
        self.enabled = bool(enabled)
        self.per_ahu_preheat = bool(per_ahu_preheat)
        self.adaptive_margin = bool(adaptive_margin)
        self.off_hysteresis = bool(off_hysteresis)
        self.exact_tou_dispatch = bool(exact_tou_dispatch)
        self.eod_boiler_cutoff = bool(eod_boiler_cutoff)
        super().__init__(building_meta_data, action_spec)
        self.soon_col = self.col.get("comfort_mode_soon")

    def reset(self):
        super().reset()
        self.ema_coil = 0.0
        self._current_weights = (self.ELECTRIC_WEIGHT, self.COMFORT_W_PER_K)
        self._now_active = False

    def _is_active(self) -> bool:
        return self.enabled and (
            self.per_ahu_preheat
            or self.adaptive_margin
            or self.off_hysteresis
            or self.exact_tou_dispatch
            or self.eod_boiler_cutoff
        )

    def _weights(self, hour: float, day: int | None, count: float) -> tuple[float, float]:
        if not self.exact_tou_dispatch or not self.enabled:
            return self.ELECTRIC_WEIGHT, self.COMFORT_W_PER_K
        hr = int(hour) % 24
        is_wknd = day is not None and day >= 5
        cents = self.WEEKEND_CENTS[hr] if is_wknd else self.WEEKDAY_CENTS[hr]
        pe = cents / 100.0 / 1000.0 / 3600.0
        ce = self.ELEC_CARBON_KG_MWH[hr] / 1e6 / 3600.0
        pg = self.GAS_USD_MMBTU / self.KWH_PER_MMBTU / self.J_PER_KWH
        cg = self.GAS_CO2_KG_MMBTU / self.KWH_PER_MMBTU / self.J_PER_KWH
        me, mg = self.C_ELEC_PER_AHU, self.C_GAS_PER_AHU
        le = 0.2 * pe / (pe * me + pg * mg) + 0.2 * ce / (ce * me + cg * mg)
        lg = 0.2 * pg / (pe * me + pg * mg) + 0.2 * cg / (ce * me + cg * mg)
        ew = float(le / lg)

        occ = float(count) if np.isfinite(count) else float(self.nz)
        if occ >= 0.6 * self.nz:
            cw = self.CW_HIGH_OCC
        elif 0.0 < occ < 0.25 * self.nz:
            cw = self.CW_LOW_OCC
        else:
            cw = float(self.COMFORT_W_PER_K)
        return ew, cw

    def _preheat_targets(self, estimate, idle_low, idle_high, comfort_low, comfort_high, hour, day, soon):
        wait = self._hours_to_start(hour, day)
        self._now_active = False

        if self.per_ahu_preheat:
            soon_col = getattr(self, "soon_col", None)
            if soon_col is not None and wait <= 0.90 and not soon:
                return idle_low, idle_high, False, False

            steps_left = max(1.0, wait * 12.0 - 3.0)
            low_r = np.minimum(
                np.where(estimate < comfort_low, estimate + (comfort_low - estimate) / steps_left, comfort_low),
                comfort_low,
            )
            high_r = np.maximum(
                np.where(estimate > comfort_high, estimate - (estimate - comfort_high) / steps_left, comfort_high),
                comfort_high,
            )
            low_out = idle_low.copy()
            high_out = idle_high.copy()
            any_ahu_engaged = False

            for group in self.members:
                if not group.size:
                    continue
                gap_ahu = float(np.max(np.maximum(comfort_low[group] - estimate[group], estimate[group] - comfort_high[group])))
                if gap_ahu <= 0.03:
                    continue
                lead_ahu = float(np.clip(
                    (self.LEAD_BASE_HOURS + self.LEAD_HOURS_PER_K * max(gap_ahu, 0.0)) * self.lead_scale,
                    self.LEAD_MIN_HOURS,
                    self.LEAD_MAX_HOURS,
                ))
                if wait <= lead_ahu:
                    any_ahu_engaged = True
                    low_out[group] = low_r[group]
                    high_out[group] = high_r[group]

            if any_ahu_engaged:
                self.morning_checked = False
                return low_out, high_out, False, True
            return idle_low, idle_high, False, False

        gap = float(np.max(np.maximum(comfort_low - estimate, estimate - comfort_high)))
        lead = float(np.clip(
            (self.LEAD_BASE_HOURS + self.LEAD_HOURS_PER_K * max(gap, 0.0)) * self.lead_scale,
            self.LEAD_MIN_HOURS,
            self.LEAD_MAX_HOURS,
        ))
        if wait <= lead:
            self.morning_checked = False
            steps_left = max(1.0, wait * 12.0 - 3.0)
            low = np.where(estimate < comfort_low, estimate + (comfort_low - estimate) / steps_left, comfort_low)
            high = np.where(estimate > comfort_high, estimate - (estimate - comfort_high) / steps_left, comfort_high)
            return np.minimum(low, comfort_low), np.maximum(high, comfort_high), False, True
        return idle_low, idle_high, False, False

    def _targets(self, obs, estimate, hour, day):
        if not self._is_active():
            self._now_active = False
            return super()._targets(obs, estimate, hour, day)

        now = bool(obs[self.now_col] > 0.5) if self.now_col is not None else (self.day_start <= hour < self.day_end)
        soon_col = getattr(self, "soon_col", None)
        soon = bool(obs[soon_col] > 0.5) if soon_col is not None else True
        count = float(obs[self.count_col]) if self.count_col is not None else 1.0

        if self.adaptive_margin:
            margin = np.clip(self.OPT_BASE_MARGIN + self.OPT_MARGIN_SIGMA * self.noise, self.OPT_BASE_MARGIN, self.OPT_MAX_MARGIN)
        else:
            margin = np.clip(self.BASE_MARGIN + self.MARGIN_SIGMA * self.noise, self.BASE_MARGIN, self.MAX_MARGIN)

        comfort_low = self.comfort[0] + margin
        comfort_high = self.comfort[1] - margin
        idle_low = np.full(self.nz, self.comfort[0] - self.SETBACK_COLD)
        idle_high = np.full(self.nz, self.comfort[1] + self.SETBACK_WARM)

        if now:
            elapsed = (hour - self.day_start) % 24.0
            if not self.morning_checked and elapsed < 0.5:
                if self.per_ahu_preheat:
                    if np.isfinite(count) and count == 0.0 and elapsed >= 0.20:
                        self.morning_checked = True
                    elif not np.isfinite(count) or count > 0.0:
                        late = float(np.max(np.maximum(self.comfort[0] - estimate, estimate - self.comfort[1])))
                        self.lead_scale = float(np.clip(self.lead_scale * (1.3 if late > 0.25 else 0.96), 0.5, 4.0))
                        self.morning_checked = True
                else:
                    late = float(np.max(np.maximum(self.comfort[0] - estimate, estimate - self.comfort[1])))
                    self.lead_scale = float(np.clip(self.lead_scale * (1.3 if late > 0.25 else 0.96), 0.5, 4.0))
                    self.morning_checked = True

            if self.per_ahu_preheat:
                exp_ppl = max(self.peak, 1.5 * self.nz, 15.0)
                confirm_steps = max(3, int(math.ceil(260.0 / exp_ppl)))
                confirm_h = min(self.EMPTY_CONFIRM_HOURS, confirm_steps / 12.0)
            else:
                confirm_h = self.EMPTY_CONFIRM_HOURS

            empty = np.isfinite(count) and count == 0.0 and elapsed >= confirm_h
            if empty:
                self._now_active = False
                return idle_low, idle_high, now, False

            self._now_active = True
            low, high = comfort_low.copy(), comfort_high.copy()
            if self.OCC_ENABLED and not self.sense_dead and not self.day_off and self.leaving and self.released.any():
                gone = self.released
                rel_cold = self.OPT_RELEASE_COLD if self.adaptive_margin else self.OCC_RELEASE_COLD
                low = np.where(gone, self.comfort[0] - rel_cold, low)
                high = np.where(gone, self.comfort[1] + self.OCC_RELEASE_WARM, high)
                self.stats["released_zone_steps"] += int(gone.sum())
            return low, high, now, True

        return self._preheat_targets(estimate, idle_low, idle_high, comfort_low, comfort_high, hour, day, soon)

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        if not self._is_active() or (not self.exact_tou_dispatch and not self.off_hysteresis):
            return super()._dispatch(group, temp, low, high, load, mass, outside, water, max_flow, engaged)

        ew, cw = self._current_weights if (self.exact_tou_dispatch and self.enabled) else (self.ELECTRIC_WEIGHT, self.COMFORT_W_PER_K)
        gain = self.gain[group]
        tie = self.coupling[group]
        pull = load + tie * mass
        need_low = (low - temp) / gain + tie * low - pull
        need_high = (high - temp) / gain + tie * high - pull
        floating = (temp + gain * pull) / (1.0 + gain * tie)

        if self.off_hysteresis and self._now_active:
            low_off = np.where(low > self.comfort[0], self.comfort[0] + self.OFF_HYST_FRAC * (low - self.comfort[0]), low)
            high_off = np.where(high < self.comfort[1], self.comfort[1] - self.OFF_HYST_FRAC * (self.comfort[1] - high), high)
            miss_off = np.maximum(low_off - floating, 0.0) + np.maximum(floating - high_off, 0.0)
        else:
            miss_off = np.maximum(low - floating, 0.0) + np.maximum(floating - high, 0.0)

        cost_off = cw * float(miss_off.sum())
        off = {
            "run": 0,
            "pressure": 0.0,
            "setpoint": 305.0,
            "recirc": self.RECIRCULATION_CAP,
            "damper": np.full(group.size, self.DAMPER_FLOOR),
            "conductance": np.zeros(group.size),
            "supply": np.full(group.size, outside),
            "coil": np.zeros(group.size),
            "miss": float(miss_off.sum()),
        }
        if cost_off <= 0.0 or not engaged:
            return off

        weights = self.last_flow[group]
        back = float(np.sum(weights * temp) / max(np.sum(weights), 1e-9))
        p, s, r = self.grid_p, self.grid_s, self.grid_r

        # Exact zero-chiller economizer points r* when cooling is active and ambient < return.
        if self.exact_tou_dispatch and back > outside + 0.5 and np.any(temp > high - 0.5):
            pe_grid, se_grid = np.meshgrid(self.ECO_PRESSURES, self.ECO_SETPOINTS, indexing="ij")
            p_eco, s_eco = pe_grid.ravel(), se_grid.ravel()
            r_eco = np.clip((s_eco - outside) / (back - outside), 0.0, self.RECIRCULATION_CAP)
            p = np.concatenate([p, p_eco])
            s = np.concatenate([s, s_eco])
            r = np.concatenate([r, r_eco])

        mixed = r * back + (1.0 - r) * outside
        supply = np.minimum(s, mixed)[:, None]
        full = self.AIR_WK * max_flow[None, :] * np.sqrt(p / self.DESIGN_PRESSURE)[:, None]
        least = self.DAMPER_FLOOR * full
        hot = min(self.DISCHARGE_LIMIT, water)
        lo, hi = low[None, :], high[None, :]
        nl, nh = need_low[None, :], need_high[None, :]

        heat = least * (supply - lo) < nl
        span = np.maximum(hot - lo, 0.5)
        water_cap = self.COIL_WK * math.sqrt(20.0) * np.maximum(water - supply, 0.0)
        useful = np.maximum(least, water_cap / np.maximum(hot - supply, 0.5))
        g_heat = np.clip(np.maximum(least, nl / span), least, np.minimum(full, useful))
        warm_air = supply > lo + 0.5
        g_warm = np.clip(nl / np.maximum(supply - lo, 0.5), least, full)
        g_heat = np.where(warm_air, g_warm, g_heat)
        coil = np.clip(
            nl + g_heat * (lo - supply),
            0.0,
            np.minimum(g_heat * np.maximum(hot - supply, 0.0), water_cap),
        )

        cool = least * (supply - hi) > nh
        g_cool = np.where(
            supply < hi - 0.3,
            np.clip(-nh / np.maximum(hi - supply, 0.3), least, full),
            np.where(supply < temp[None, :], full, least),
        )
        conductance = np.where(heat, g_heat, np.where(cool, g_cool, least))
        coil = np.where(heat, coil, 0.0)

        after = (temp[None, :] + gain[None, :] * (coil + conductance * supply + pull[None, :])) / (
            1.0 + gain[None, :] * (conductance + tie[None, :])
        )
        miss = np.maximum(lo - after, 0.0) + np.maximum(after - hi, 0.0)
        air = conductance.sum(axis=1)
        fan = air / self.AIR_WK * np.maximum(p, self.PRESSURE_FLOOR) / self.FAN_EFFICIENCY * (2.0 - r)
        chiller = air * np.maximum(mixed - supply[:, 0], 0.0) / self.COOLING_COP
        if self.exact_tou_dispatch:
            lift_c = np.maximum(water - supply, 1.0)
            want_c = coil / (self.COIL_WK * lift_c)
            p_bar = np.clip(np.max(want_c, axis=1) ** 2 * 1.03, 0.0, 20.0)
            pump_est = (want_c.sum(axis=1) / 3600.0) * (p_bar * 1e5) / 0.98
        else:
            pump_est = 0.0

        cost = ew * (fan + chiller + pump_est) + coil.sum(axis=1) + cw * miss.sum(axis=1)
        best = int(np.argmin(cost))
        if cost_off <= cost[best]:
            return off

        p_sel = float(p[best])
        cond_sel = conductance[best].copy()
        full_exact = full[best]
        coil_b = coil[best]

        # Continuous static pressure tightening: drop P to the minimum needed by active zones.
        if self.exact_tou_dispatch:
            active = heat[best] | cool[best]
            if np.any(active):
                req_ratio = float(np.max(cond_sel[active] / (self.AIR_WK * max_flow[active])))
                p_exact = float(np.clip(self.DESIGN_PRESSURE * (req_ratio ** 2), self.PRESSURE_FLOOR, p_sel))
            else:
                p_exact = self.PRESSURE_FLOOR

            if p_exact < p_sel:
                p_sel = p_exact
                full_exact = self.AIR_WK * max_flow * math.sqrt(p_sel / self.DESIGN_PRESSURE)
                least_exact = self.DAMPER_FLOOR * full_exact
                cond_sel = np.where(active, np.clip(cond_sel, least_exact, full_exact), least_exact)
                sup_b = float(supply[best, 0])
                wcap_b = self.COIL_WK * math.sqrt(20.0) * max(water - sup_b, 0.0)
                coil_b = np.where(
                    heat[best],
                    np.clip(
                        need_low + cond_sel * (low - sup_b),
                        0.0,
                        np.minimum(cond_sel * max(hot - sup_b, 0.0), wcap_b),
                    ),
                    0.0,
                )

        return {
            "run": 1,
            "pressure": p_sel,
            "setpoint": float(s[best]),
            "recirc": float(r[best]),
            "damper": np.clip(cond_sel / np.maximum(full_exact, 1e-9), self.DAMPER_FLOOR, 1.0),
            "conductance": cond_sel,
            "supply": np.full(group.size, float(supply[best, 0])),
            "coil": coil_b,
            "miss": float(miss[best].sum()),
        }

    def get_action(self, obs):
        if not self._is_active():
            return super().get_action(obs)
        return super().get_action(obs)

    def _decide(self, obs):
        if not self._is_active():
            return super()._decide(obs)

        obs = np.asarray(obs, dtype=float).reshape(-1)
        reading = self._zone_temperatures(obs)
        self._observe(reading)
        try:
            self._sense(obs)
        except Exception:
            self.sense_dead = True
            self.released[:] = False
        hour, day = self._clock(obs)
        now_flag = bool(obs[self.now_col] > 0.5) if self.now_col is not None else True
        count = float(obs[self.count_col]) if self.count_col is not None else 1.0

        estimate = reading
        if self.applied:
            estimate = self._step_model(reading, self.applied[-1], self._mode_load(self.applied[-1][3]))
            estimate = np.clip(estimate, reading - 6.0, reading + 6.0)
        mass_now = self.mass + self.MASS_RATE * (estimate - self.mass)
        low, high, now, engaged = self._targets(obs, estimate, hour, day)
        self._now_active = bool(now and engaged)
        load = self._mode_load(now_flag)
        self.debug = (estimate.copy(), low.copy(), high.copy(), reading.copy())
        outside = np.array([
            self._kelvin(obs[c], "outside_air_temperature_sensor", 290.0) if c is not None else 290.0
            for c in self.outside_col
        ])
        water = self._kelvin(obs[self.water_col], "supply_water_temperature_sensor", 330.0) if self.water_col is not None else 330.0
        max_flow = np.full(self.nz, 2.0)
        known = self.flow_col >= 0
        if np.any(known):
            listed = obs[self.flow_col[known]]
            max_flow[known] = np.where(np.isfinite(listed) & (listed > 0.01) & (listed < 100.0), listed, 2.0)

        self._current_weights = self._weights(hour, day, count)

        continuous = np.full(self.n_continuous, -1.0, dtype=np.float32)
        discrete = np.zeros(self.n_discrete, dtype=np.int32)
        conductance = np.zeros(self.nz)
        supply = np.full(self.nz, 290.0)
        coil = np.zeros(self.nz)
        for a, group in enumerate(self.members):
            if not group.size:
                continue
            plan = self._dispatch(
                group,
                estimate[group],
                low[group],
                high[group],
                load[group],
                mass_now[group],
                float(outside[a]),
                water,
                max_flow[group],
                engaged,
            )
            discrete[a] = plan["run"]
            self.stats["ahu_on_steps" if plan["run"] else "ahu_off_steps"] += 1
            self.stats["shortfall_k"] += plan["miss"]
            name = self.ahus[a]
            continuous[self.sat_slot[a]] = self._encode(f"{name}_supply_air_temperature_setpoint", plan["setpoint"], 285.0, 305.0)
            continuous[self.pressure_slot[a]] = self._encode(f"{name}_supply_air_static_pressure_setpoint", plan["pressure"], 0.0, 2000.0)
            continuous[self.recirc_slot[a]] = self._encode(f"{name}_recirculation_percentage_command", plan["recirc"], 0.0, 1.0)
            continuous[self.damper_slot[group]] = self._encode("supply_air_damper_percentage_command", plan["damper"], 0.0, 1.0)
            conductance[group] = plan["conductance"]
            supply[group] = plan["supply"]
            coil[group] = plan["coil"]

        lift = np.maximum(water - supply, 1.0)
        want = coil / (self.COIL_WK * lift)
        pressure = float(np.clip(np.max(want) ** 2 * 1.03, 0.0, 20.0)) if np.any(coil > 1.0) else 0.0
        if pressure > 0.0:
            valve = np.clip(want / math.sqrt(pressure), 0.0, 1.0)
            discrete[-1] = 1
            self.heat_clock = 0
        else:
            valve = np.zeros(self.nz)
            self.heat_clock += 1
        delivered = np.minimum(
            self.COIL_WK * math.sqrt(pressure) * valve * np.maximum(water - supply, 0.0),
            conductance * np.maximum(self.DISCHARGE_LIMIT - supply, 0.0),
        )
        self.ema_coil = 0.85 * self.ema_coil + 0.15 * float(delivered.sum())
        continuous[self.valve_slot] = self._encode("reheat_valve_percentage_command", valve, 0.0, 1.0)

        if self.water_slot:
            if pressure > 9.0:
                self.boost_until = self.k + 36
            target = self.HOT_WATER_IDLE
            if self.heat_clock < 24:
                target = self.HOT_WATER_BOOST if self.k < self.boost_until else self.HOT_WATER_ACTIVE
            if self.eod_boiler_cutoff:
                if not engaged and (now or hour >= self.day_end or hour < self.day_start - 3.2):
                    target = self.HOT_WATER_IDLE
                elif now and 0.0 < (self.day_end - hour) <= self.EOD_WINDOW_HOURS and pressure < 8.0:
                    rem_h = max(0.0, self.day_end - hour)
                    stored_j = self.LOOP_STORAGE_J_PER_K * max(water - self.LOOP_DRAW_BASE_K, 0.0)
                    need_j = max(self.ema_coil, float(delivered.sum())) * rem_h * 3600.0 * 1.30
                    if stored_j >= need_j:
                        target = self.HOT_WATER_IDLE
            continuous[self.water_slot[0]] = self._encode("supply_water_temperature_setpoint", target, 310.0, 350.0)

        if len(self.pressure_slot) > self.na:
            continuous[self.pressure_slot[-1]] = self._encode("differential_pressure_setpoint", pressure, 0.0, 20.0)
        self.applied.append((conductance, supply, delivered, now_flag, mass_now))
        if len(self.applied) > 4:
            del self.applied[0]
        moving = conductance / self.AIR_WK
        if np.any(moving > 0.0):
            self.last_flow = np.where(moving > 0.0, moving, 1e-3)
        self.k += 1
        return {
            "continuous_action": np.clip(np.nan_to_num(continuous, nan=-1.0), -1.0, 1.0).astype(np.float32),
            "discrete_action": discrete.astype(np.int32),
        }
