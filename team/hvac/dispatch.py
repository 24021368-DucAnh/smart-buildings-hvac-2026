"""Core adaptive HVAC dispatch on top of nmindui V2 (Apache-2.0).

Combines four verified mechanisms in one single-inheritance class:
- Flow-preserving static-pressure trim (R04)
- Earned comfort-margin relaxation adapted from CtrlX, Apache-2.0 (R20)
- Morning Scenario MPC for preheat and occupied recovery (R26C)
- Verified 5-minute closing-step guard (R27)
"""

import math

import numpy as np

from .nmindui_original import HeatBalanceDispatchPolicy


def trim_pressure(
    pressure_pa: float,
    dampers: np.ndarray,
    *,
    floor_pa: float = HeatBalanceDispatchPolicy.PRESSURE_FLOOR,
) -> tuple[float, np.ndarray]:
    """Lower AHU static pressure while preserving every zone's airflow."""
    if not math.isfinite(pressure_pa) or pressure_pa < 0.0:
        raise ValueError("pressure_pa must be finite and nonnegative")
    if not math.isfinite(floor_pa) or floor_pa <= 0.0:
        raise ValueError("floor_pa must be finite and positive")
    result = np.array(dampers, dtype=float, copy=True)
    if result.ndim != 1 or not result.size:
        raise ValueError("dampers must be a nonempty one-dimensional array")
    if not np.all(np.isfinite(result) & (result >= 0.0) & (result <= 1.0)):
        raise ValueError("damper openings must be finite and in [0, 1]")

    pressure_pa = float(pressure_pa)
    if pressure_pa <= floor_pa:
        return pressure_pa, result

    maximum = float(result.max())
    new_pressure = float(max(floor_pa, pressure_pa * maximum**2))
    if new_pressure < pressure_pa:
        result *= math.sqrt(pressure_pa) / math.sqrt(new_pressure)
        np.minimum(result, 1.0, out=result)
    return new_pressure, result


class AdaptiveDispatchPolicy(HeatBalanceDispatchPolicy):
    """Unified base controller: pressure trim, earned margin, recovery MPC, closing guard."""

    name = "team3_adaptive_dispatch"
    RELAX_MAX = 0.04
    RELAX_UP = 0.0004
    RELAX_DOWN = 0.01
    SETTLE_HOURS = 1.0
    RECOVERY_STEPS = 36

    def __init__(
        self,
        meta,
        action_spec=None,
        *,
        pressure_trim_enabled=True,
        earned_margin_enabled=True,
        startup_enabled=True,
        closing_enabled=True,
    ):
        self.pressure_trim_enabled = bool(pressure_trim_enabled)
        self.earned_margin_enabled = bool(earned_margin_enabled)
        self.startup_enabled = bool(startup_enabled)
        self.closing_enabled = bool(closing_enabled)
        super().__init__(meta, action_spec)

    def reset(self):
        super().reset()
        self.last_action = None
        # R04 pressure trim stats
        self.on_plans = 0
        self.eligible_plans = 0
        self.trimmed_plans = 0
        self.modeled_fan_Wh_before = 0.0
        self.modeled_fan_Wh_after = 0.0
        self.max_flow_relative_error = 0.0
        # R20 earned margin stats
        self.margin_credit = np.zeros(self.nz)
        self.margin_relax_steps = 0
        self.margin_relax_K_zone_steps = 0.0
        self.margin_relax_max_K = 0.0
        self.margin_violating_zone_steps = 0
        # R27 closing guard state
        self.previous_minute = None
        self.closing_steps = 0
        # R26C morning recovery MPC state
        self.start_steps = 0
        self.start_checks = 0
        self.deferred = 0
        self.zone_holds = 0
        self.split_calls = 0
        self.started = set()
        self.valid_outdoor = set()

    def _apply_earned_margin(self, low, high, now, engaged, estimate, hour):
        if not self.earned_margin_enabled:
            return low, high
        if (
            not now
            or not engaged
            or self.seen is None
            or (hour - self.day_start) % 24.0 < self.SETTLE_HOURS
        ):
            self.margin_credit.fill(0.0)
            return low, high
        eligible = (low >= self.comfort[0]) & (high <= self.comfort[1])
        inside = (
            np.isfinite(self.seen)
            & np.isfinite(estimate)
            & (self.seen >= self.comfort[0])
            & (self.seen <= self.comfort[1])
            & (estimate >= self.comfort[0])
            & (estimate <= self.comfort[1])
        )
        self.margin_credit = np.where(
            eligible,
            np.clip(
                self.margin_credit + np.where(inside, self.RELAX_UP, -self.RELAX_DOWN),
                0.0,
                self.RELAX_MAX,
            ),
            0.0,
        )
        self.margin_violating_zone_steps += int(np.sum(eligible & ~inside))
        remaining = max(0.0, self.BASE_MARGIN - self.RELAX_MAX)
        available = np.maximum(
            np.minimum(low - self.comfort[0], self.comfort[1] - high) - remaining, 0.0
        )
        relaxation = np.where(eligible & inside, np.minimum(self.margin_credit, available), 0.0)
        if np.any(relaxation > 0.0):
            self.margin_relax_steps += 1
            self.margin_relax_K_zone_steps += float(relaxation.sum())
            self.margin_relax_max_K = max(self.margin_relax_max_K, float(relaxation.max()))
        return low - relaxation, high + relaxation

    def _apply_closing_step(self, obs, hour, now, engaged):
        previous, self.previous_minute = self.previous_minute, None
        if (
            not self.closing_enabled
            or "evening_start_hour" not in self.meta
            or self.now_col is None
            or obs[self.now_col] != 1
            or not now
            or not engaged
            or not np.isfinite(hour)
        ):
            return engaged
        sin, cos = self.col.get("hod_sin_000"), self.col.get("hod_cos_000")
        soon = self.col.get("comfort_mode_soon")
        if sin is None or cos is None or soon is None:
            return engaged
        if not abs(np.hypot(obs[sin], obs[cos]) - 1.0) < 1e-4:
            return engaged
        minute = hour * 60.0
        self.previous_minute = minute
        # Require a measured 5-minute cadence and a scheduled transition at day_end - 5 min.
        if (
            previous is not None
            and abs(minute - previous - 5.0) < 0.001
            and abs(self.day_end * 60.0 - minute - 5.0) < 0.001
            and obs[soon] == 0
        ):
            self.closing_steps += 1
            return False
        return engaged

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        low, high = self._apply_earned_margin(low, high, now, engaged, estimate, hour)
        engaged = self._apply_closing_step(obs, hour, now, engaged)

        self.start_steps = 0
        if now or not engaged:
            self.started.clear()
        elif (
            self.startup_enabled
            and self.now_col is not None
            and obs[self.now_col] == 0
            and self.count_col is not None
            and obs[self.count_col] == 0
            and day is not None
            and "hod_sin_000" in self.col
            and "hod_cos_000" in self.col
            and self.water_col is not None
            and np.isfinite(obs[self.water_col])
            and np.isfinite(obs[self.temp_col]).all()
        ):
            self.valid_outdoor = {
                a for a, col in enumerate(self.outside_col)
                if col is not None and np.isfinite(obs[col])
            }
            self.start_steps = max(0, round(self._hours_to_start(hour, day) * 12) - 3)
        return low, high, now, engaged

    def _base_plan(self, *args):
        return HeatBalanceDispatchPolicy._dispatch(self, *args)

    def _other_pump(self, group, water):
        if not self.applied:
            return 0.0, 0.0, False
        heat, supply = self.applied[-1][2], self.applied[-1][1]
        other = np.ones(self.nz, dtype=bool)
        other[group] = False
        want = heat[other] / (self.COIL_WK * np.maximum(water - supply[other], 1.0))
        return float(want.sum()), float(want.max(initial=0.0)), bool(np.any(heat[other] > 1.0))

    def _predict(self, group, temp, mass, load, plan):
        gain, tie = self.gain[group], self.coupling[group]
        return (
            temp + gain * (plan["coil"] + plan["conductance"] * plan["supply"] + tie * mass + load)
        ) / (1.0 + gain * (plan["conductance"] + tie))

    def _energy(self, plan, back, outside, water, other):
        air = plan["conductance"].sum(axis=1)
        pressure = np.maximum(
            self.PRESSURE_FLOOR, plan["pressure"] * plan["damper"].max(axis=1) ** 2
        )
        fan = air / self.AIR_WK * pressure / self.FAN_EFFICIENCY * (2.0 - plan["recirc"])
        mixed = plan["recirc"] * back + (1.0 - plan["recirc"]) * outside
        chiller = air * np.maximum(mixed - plan["supply"][:, 0], 0.0) / self.COOLING_COP
        want = plan["coil"] / (self.COIL_WK * np.maximum(water - plan["supply"], 1.0))
        other_sum, other_max, other_on = other
        pump_pressure = np.minimum(20.0, 1.03 * np.maximum(want.max(axis=1), other_max) ** 2)
        pump_pressure = np.where(np.any(plan["coil"] > 1.0, axis=1) | other_on, pump_pressure, 0.0)
        volume = (want.sum(axis=1) + other_sum) * self.COIL_WK / (4180.0 * 1000.0)
        other_pressure = min(20.0, 1.03 * other_max**2) if other_on else 0.0
        pump = np.maximum(
            0.0,
            1e5 / 0.98 * (pump_pressure * volume - other_pressure * other_sum * self.COIL_WK / (4180.0 * 1000.0)),
        )
        return self.ELECTRIC_WEIGHT * (fan + chiller + pump) + plan["coil"].sum(axis=1)

    @staticmethod
    def _gap(temp, low, high):
        return np.maximum(low - temp, 0.0) + np.maximum(temp - high, 0.0)

    def _stage(
        self, group, temp, mass, load, low, high, outside, water, max_flow, previous_flow, controls, other
    ):
        p = self.PRESSURE_FLOOR * np.exp(
            math.log(self.DESIGN_PRESSURE / self.PRESSURE_FLOOR) * controls[:, 0]
        )
        s, r = 285.0 + 20.0 * controls[:, 1], self.RECIRCULATION_CAP * controls[:, 2]
        eligible = (low >= self.comfort[0]) & (high <= self.comfort[1])
        reserve = controls[:, 3, None] * (high - low) * eligible
        lo, hi = low + reserve, high - reserve
        gain, tie = self.gain[group], self.coupling[group]
        pull = load + tie * mass
        nl, nh = (lo - temp) / gain + tie * lo - pull, (hi - temp) / gain + tie * hi - pull
        back = (previous_flow * temp).sum(axis=1) / np.maximum(previous_flow.sum(axis=1), 1e-9)
        mixed = r * back + (1.0 - r) * outside
        supply = np.minimum(s, mixed)[:, None]
        full = self.AIR_WK * max_flow * np.sqrt(p / self.DESIGN_PRESSURE)[:, None]
        least = self.DAMPER_FLOOR * full
        hot = min(self.DISCHARGE_LIMIT, water)
        water_cap = self.COIL_WK * math.sqrt(20.0) * np.maximum(water - supply, 0.0)
        useful = np.maximum(least, water_cap / np.maximum(hot - supply, 0.5))
        heating = least * (supply - lo) < nl
        g_heat = np.clip(
            np.maximum(least, nl / np.maximum(hot - lo, 0.5)), least, np.minimum(full, useful)
        )
        g_heat = np.where(
            supply > lo + 0.5, np.clip(nl / np.maximum(supply - lo, 0.5), least, full), g_heat
        )
        coil = np.clip(
            nl + g_heat * (lo - supply), 0.0, np.minimum(g_heat * np.maximum(hot - supply, 0.0), water_cap)
        )
        cooling = least * (supply - hi) > nh
        g_cool = np.where(
            supply < hi - 0.3,
            np.clip(-nh / np.maximum(hi - supply, 0.3), least, full),
            np.where(supply < temp, full, least),
        )
        conductance = np.where(heating, g_heat, np.where(cooling, g_cool, least))
        coil = np.where(heating, coil, 0.0)
        coil = np.where((np.any(coil > 1.0, axis=1) | other[2])[:, None], coil, 0.0)
        run = controls[:, 4] >= 0.5
        return {
            "run": run.astype(int),
            "pressure": np.where(run, p, 0.0),
            "setpoint": np.where(run, s, 305.0),
            "recirc": np.where(run, r, self.RECIRCULATION_CAP),
            "damper": np.where(
                run[:, None],
                np.clip(conductance / np.maximum(full, 1e-9), self.DAMPER_FLOOR, 1.0),
                self.DAMPER_FLOOR,
            ),
            "conductance": np.where(run[:, None], conductance, 0.0),
            "supply": np.where(run[:, None], np.broadcast_to(supply, temp.shape), outside),
            "coil": np.where(run[:, None], coil, 0.0),
        }

    def _schedule(self, group, temp, low, high, load, mass, outside, water, max_flow, base):
        n = self.start_steps
        noise = self.noise[group]
        margin = np.clip(
            self.BASE_MARGIN + self.MARGIN_SIGMA * noise, self.BASE_MARGIN, self.MAX_MARGIN
        )
        goal, ceiling = self.comfort[0] + margin, self.comfort[1] - margin
        if (
            outside >= self.comfort[0]
            or water < self.DISCHARGE_LIMIT
            or np.any(temp > ceiling)
            or np.any(goal >= ceiling)
        ):
            return None

        lead = np.maximum(
            self.LEAD_MIN_HOURS, self.LEAD_BASE_HOURS + self.LEAD_HOURS_PER_K * np.maximum(goal - temp, 0.0)
        )
        slack = np.maximum(0, n + 3 - np.ceil(12 * lead).astype(int))
        if not slack.any():
            return None
        delays = np.unique(
            np.stack([np.zeros_like(slack), np.full_like(slack, slack.min()), slack // 2, slack]),
            axis=0,
        )
        first = [base]
        for delay in delays[1:]:
            hold = delay > 0
            relaxed = np.where(hold, np.minimum(low, self.comfort[0] - self.SETBACK_COLD), low)
            first.append(
                self._base_plan(
                    group, temp, relaxed, high, load, mass, outside, water, max_flow, not hold.all()
                )
            )
        gain, tie = self.gain[group], self.coupling[group]
        stress = noise * (1.0 / gain + tie)
        scenarios = np.stack([load, load - stress])
        demand = np.repeat(scenarios, len(delays), axis=0)
        delays = np.tile(delays, (2, 1))
        state = np.broadcast_to(temp, delays.shape)
        slab = np.broadcast_to(mass, delays.shape).copy()
        flow = np.broadcast_to(self.last_flow[group], delays.shape)
        controls = np.ones((len(delays), 5))
        controls[:, 3] = 0.0
        energy = np.zeros(len(delays))
        feasible = np.ones(len(delays), dtype=bool)
        forecast_water = min(water, self.HOT_WATER_ACTIVE)
        other = self._other_pump(group, water)
        opening = n + 3
        for t in range(opening + self.RECOVERY_STEPS):
            if t == 1:
                water = forecast_water
                other = self._other_pump(group, water)
            if t == opening:
                demand += self.mode_step[group]
            if t == 0:
                plan = {key: np.asarray([a[key] for a in first] * 2) for key in base if key != "miss"}
                pump = np.any(plan["coil"] > 1.0, axis=1) | other[2]
                plan["coil"][~pump] = 0.0
                controls[:, 4] = plan["run"]
            else:
                ramp = np.minimum(goal, state + (goal - state) / max(1, n - t))
                waiting = delays > t
                low_t = np.where(waiting, np.minimum(ramp, self.comfort[0] - self.SETBACK_COLD), ramp)
                controls[:, 4] = ~waiting.all(axis=1)
                need = (low_t - state) / gain + tie * (low_t - slab) - demand
                fraction = need / (self.AIR_WK * max_flow * np.maximum(self.DISCHARGE_LIMIT - low_t, 0.5))
                ratio = np.clip(fraction.max(axis=1), 0.0, 1.0) ** 2
                p = np.maximum(self.PRESSURE_FLOOR, self.DESIGN_PRESSURE * ratio)
                controls[:, 0] = np.log(p / self.PRESSURE_FLOOR) / np.log(
                    self.DESIGN_PRESSURE / self.PRESSURE_FLOOR
                )
                plan = self._stage(
                    group, state, slab, demand, low_t, ceiling, outside, water, max_flow, flow, controls, other
                )
            back = (state * flow).sum(axis=1) / np.maximum(flow.sum(axis=1), 1e-9)
            energy += self._energy(plan, back, outside, water, other)
            state = self._predict(group, state, slab, demand, plan)
            slab += self.MASS_RATE * (state - slab)
            flow = np.where(controls[:, 4, None] > 0, plan["conductance"] / self.AIR_WK, flow)
            if t >= n - 1:
                gap = self._gap(state, goal, ceiling).reshape(2, -1, len(group))
                feasible &= np.all(gap <= gap[:, :1] + 1e-8, axis=2).ravel()
                if not feasible.reshape(2, -1).all(axis=0)[1:].any():
                    return None
        cost = energy.reshape(2, -1)
        for values, scale in ((state, 1.0 / gain), (slab, tie / self.MASS_RATE)):
            values = values.reshape(2, -1, len(group))
            cost += (np.maximum(values[:, :1] - values, 0.0) * scale).sum(axis=2)
        regret = np.max(cost - cost[:, :1], axis=0)
        valid = feasible.reshape(2, -1).all(axis=0) & np.isfinite(regret)
        best = np.argmin(np.where(valid, regret, np.inf))
        if valid[best] and regret[best] < -1e-6:
            return delays[best] > 0, first[best]
        return None

    def _trim_selected_plan(self, plan, max_flow):
        if not self.pressure_trim_enabled or not plan["run"]:
            return plan
        self.on_plans += 1
        pressure, dampers = plan["pressure"], plan["damper"]
        flow = dampers * max_flow * math.sqrt(pressure / self.DESIGN_PRESSURE)
        fan_wh_per_flow_pa = (2.0 - plan["recirc"]) * self.STEP_SECONDS / (3600.0 * self.FAN_EFFICIENCY)
        old_fan_wh = float(flow.sum()) * pressure * fan_wh_per_flow_pa
        self.modeled_fan_Wh_before += old_fan_wh
        if pressure <= self.PRESSURE_FLOOR or dampers.max() >= 1.0:
            self.modeled_fan_Wh_after += old_fan_wh
            return plan

        self.eligible_plans += 1
        new_pressure, new_dampers = trim_pressure(pressure, dampers, floor_pa=self.PRESSURE_FLOOR)
        if new_pressure >= pressure:
            self.modeled_fan_Wh_after += old_fan_wh
            return plan

        self.trimmed_plans += 1
        new_flow = new_dampers * max_flow * math.sqrt(new_pressure / self.DESIGN_PRESSURE)
        self.modeled_fan_Wh_after += float(new_flow.sum()) * new_pressure * fan_wh_per_flow_pa
        relative_error = np.divide(
            np.abs(new_flow - flow), flow, out=np.zeros_like(flow), where=flow > 0.0
        )
        self.max_flow_relative_error = max(self.max_flow_relative_error, float(relative_error.max()))
        return {**plan, "pressure": new_pressure, "damper": new_dampers}

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        args = (group, temp, low, high, load, mass, outside, water, max_flow)
        base = self._base_plan(*args, engaged)
        key = int(group[0])
        if (
            self.start_steps > 1
            and base["run"]
            and key not in self.started
            and np.any(base["coil"] > 1.0)
            and self.zone_ahu[key] in self.valid_outdoor
        ):
            self.start_checks += 1
            schedule = self._schedule(*args, base)
            if schedule is None:
                self.started.add(key)
            else:
                hold, plan = schedule
                if hold.all():
                    self.deferred += 1
                    return plan
                if plan["run"] and np.any(plan["coil"][hold] < base["coil"][hold] - 1.0):
                    self.split_calls += 1
                    self.zone_holds += int(hold.sum())
                    base = plan
        return self._trim_selected_plan(base, max_flow)

    def experiment_diagnostics(self):
        return {
            **super().experiment_diagnostics(),
            "on_plans": self.on_plans,
            "eligible_plans": self.eligible_plans,
            "trimmed_plans": self.trimmed_plans,
            "modeled_fan_Wh_before": self.modeled_fan_Wh_before,
            "modeled_fan_Wh_after": self.modeled_fan_Wh_after,
            "max_flow_relative_error": self.max_flow_relative_error,
            "margin_relax_steps": self.margin_relax_steps,
            "margin_relax_K_zone_steps": self.margin_relax_K_zone_steps,
            "margin_relax_max_K": self.margin_relax_max_K,
            "margin_violating_zone_steps": self.margin_violating_zone_steps,
            "closing_steps": self.closing_steps,
            "startup_checks": self.start_checks,
            "startup_deferred_ahu_steps": self.deferred,
            "split_calls": self.split_calls,
            "zone_holds": self.zone_holds,
            "recovery_changes": self.deferred + self.split_calls,
        }
