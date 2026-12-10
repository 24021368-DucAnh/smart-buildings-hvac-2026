"""R05 ranks native plans by their post-trim fan cost.

The dispatcher adapts nmindui V2's Apache-2.0 heat-balance equations. See
PROVENANCE.json for the source URL and revision. This AI-assisted variant
uses Team 3's R04 all-zone airflow constraint after the pressure-tightening
idea in ac3e07c.
"""

import math

import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy, trim_pressure


def _running_pressure_after_trim(pressure_pa, dampers, floor_pa):
    """Fan pressure for each operating point, including the AHU floor."""
    return np.maximum(floor_pa, pressure_pa * dampers.max(axis=1) ** 2)


class Team3PostTrimRankingPolicy(Team3FlowPreservingPressurePolicy):
    """Evaluate the existing dispatch grid with R04's pressure trim in its fan term."""

    name = "team3_post_trim_rank_r05"

    def __init__(
        self, building_meta_data, action_spec=None, *,
        ranking_trim_enabled=True, pressure_trim_enabled=True,
    ):
        self.ranking_trim_enabled = bool(ranking_trim_enabled)
        super().__init__(building_meta_data, action_spec, pressure_trim_enabled=pressure_trim_enabled)

    def reset(self):
        super().reset()
        self.rank_evaluations = 0
        self.rank_changed = 0
        self.off_to_on = 0

    def _rank_candidates(self, p, r, dampers, air, chiller, coil, miss, cost_off):
        """Choose an ON row or OFF using the original thermal and comfort terms."""
        coil_cost = coil.sum(axis=1)
        comfort_cost = self.COMFORT_W_PER_K * miss.sum(axis=1)

        def winner(fan_pressure):
            fan = air / self.AIR_WK * fan_pressure / self.FAN_EFFICIENCY * (2.0 - r)
            cost = self.ELECTRIC_WEIGHT * (fan + chiller) + coil_cost + comfort_cost
            best = int(np.argmin(cost))
            return None if cost_off <= cost[best] else best

        old_best = winner(np.maximum(p, self.PRESSURE_FLOOR))
        best = winner(_running_pressure_after_trim(p, dampers, self.PRESSURE_FLOOR))
        self.rank_evaluations += 1
        self.rank_changed += int(old_best != best)
        self.off_to_on += int(old_best is None and best is not None)
        return best

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        if not self.ranking_trim_enabled or not self.pressure_trim_enabled:
            return super()._dispatch(group, temp, low, high, load, mass, outside, water, max_flow, engaged)

        # Keep the nmindui dispatch equations and original grid rows together.
        gain = self.gain[group]
        tie = self.coupling[group]
        pull = load + tie * mass
        need_low = (low - temp) / gain + tie * low - pull
        need_high = (high - temp) / gain + tie * high - pull
        floating = (temp + gain * pull) / (1.0 + gain * tie)
        miss_off = np.maximum(low - floating, 0.0) + np.maximum(floating - high, 0.0)
        cost_off = self.COMFORT_W_PER_K * float(miss_off.sum())
        off = {
            "run": 0, "pressure": 0.0, "setpoint": 305.0, "recirc": self.RECIRCULATION_CAP,
            "damper": np.full(group.size, self.DAMPER_FLOOR), "conductance": np.zeros(group.size),
            "supply": np.full(group.size, outside), "coil": np.zeros(group.size), "miss": float(miss_off.sum()),
        }
        if cost_off <= 0.0 or not engaged:
            return off
        weights = self.last_flow[group]
        back = float(np.sum(weights * temp) / max(np.sum(weights), 1e-9))
        p, s, r = self.grid_p, self.grid_s, self.grid_r
        mixed = r * back + (1.0 - r) * outside
        supply = np.minimum(s, mixed)[:, None]
        full = self.AIR_WK * max_flow[None, :] * np.sqrt(p / self.DESIGN_PRESSURE)[:, None]
        least = self.DAMPER_FLOOR * full
        hot = min(self.DISCHARGE_LIMIT, water)
        lo, hi = low[None, :], high[None, :]
        nl, nh = need_low[None, :], need_high[None, :]

        # Heating branch: least air that lets the coil cover the need.
        heat = least * (supply - lo) < nl
        span = np.maximum(hot - lo, 0.5)
        water_cap = self.COIL_WK * math.sqrt(20.0) * np.maximum(water - supply, 0.0)
        useful = np.maximum(least, water_cap / np.maximum(hot - supply, 0.5))
        g_heat = np.clip(np.maximum(least, nl / span), least, np.minimum(full, useful))
        warm_air = supply > lo + 0.5
        g_warm = np.clip(nl / np.maximum(supply - lo, 0.5), least, full)
        g_heat = np.where(warm_air, g_warm, g_heat)
        coil = np.clip(
            nl + g_heat * (lo - supply), 0.0,
            np.minimum(g_heat * np.maximum(hot - supply, 0.0), water_cap),
        )

        # Cooling branch: just enough air at this supply temperature.
        cool = least * (supply - hi) > nh
        g_cool = np.where(
            supply < hi - 0.3, np.clip(-nh / np.maximum(hi - supply, 0.3), least, full),
            np.where(supply < temp[None, :], full, least),
        )
        conductance = np.where(heat, g_heat, np.where(cool, g_cool, least))
        coil = np.where(heat, coil, 0.0)
        after = (temp[None, :] + gain[None, :] * (coil + conductance * supply + pull[None, :])) / (
            1.0 + gain[None, :] * (conductance + tie[None, :]))
        miss = np.maximum(lo - after, 0.0) + np.maximum(after - hi, 0.0)
        air = conductance.sum(axis=1)
        chiller = air * np.maximum(mixed - supply[:, 0], 0.0) / self.COOLING_COP
        dampers = np.clip(conductance / np.maximum(full, 1e-9), self.DAMPER_FLOOR, 1.0)
        best = self._rank_candidates(p, r, dampers, air, chiller, coil, miss, cost_off)
        if best is None:
            return off

        plan = {
            "run": 1, "pressure": float(p[best]), "setpoint": float(s[best]), "recirc": float(r[best]),
            "damper": dampers[best], "conductance": conductance[best],
            "supply": np.full(group.size, float(supply[best, 0])),
            "coil": coil[best], "miss": float(miss[best].sum()),
        }
        return self._trim_selected_plan(plan, max_flow)

    def _trim_selected_plan(self, plan, max_flow):
        """Apply the frozen R04 post-selection action and diagnostic accounting."""
        self.on_plans += 1
        pressure, dampers = plan["pressure"], plan["damper"]
        flow = dampers * max_flow * math.sqrt(pressure / self.DESIGN_PRESSURE)
        fan_wh_per_flow_pa = (
            (2.0 - plan["recirc"]) * self.STEP_SECONDS / (3600.0 * self.FAN_EFFICIENCY)
        )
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

    def experiment_diagnostics(self):
        """Add same-grid ranking counters measured against R04's fan term."""
        return {
            **super().experiment_diagnostics(),
            "rank_evaluations": self.rank_evaluations,
            "rank_changed": self.rank_changed,
            "off_to_on": self.off_to_on,
        }
