"""DEV adaptive controller with causal AHU readback and pending heat."""

from dataclasses import dataclass

import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from team_tools.hvac_adaptive_policy import AdaptiveDispatchPolicy
from team_tools.hvac_lag_dispatch import plan_ahu
from team_tools.hvac_lag_response import LagResponse
from team_tools.hvac_thermal_dispatch import AIR_CAPACITY, MAX_DISCHARGE_K


@dataclass(frozen=True)
class DispatchTuning:
    horizon: int = 3
    water_price: float = .065
    fan_price: float = .16

    def __post_init__(self):
        prices = np.array([self.water_price, self.fan_price])
        if (not isinstance(self.horizon, int) or not 1 <= self.horizon <= 6
                or not np.isfinite(prices).all() or np.any(prices < 0)):
            raise ValueError("Invalid dispatch horizon or energy weighting")


@dataclass
class IssuedHeat:
    zone: np.ndarray
    supply: float
    damper_capacity: np.ndarray
    valves: np.ndarray
    water_k: float

    def delivered(self, measured_flow, observed_water):
        if measured_flow <= 0 or self.damper_capacity.sum() <= 0:
            return np.zeros_like(self.zone)
        flow = measured_flow * self.damper_capacity / self.damper_capacity.sum()
        water = (self.water_k + observed_water) * .5
        air_heat = AIR_CAPACITY * flow * (self.supply - self.zone)
        coil_limit = AIR_CAPACITY * flow * max(MAX_DISCHARGE_K - self.supply, 0)
        return air_heat + np.minimum(coil_limit, .56 * self.valves * max(water - self.supply, 0))


class ReadbackDispatchPolicy(AdaptiveDispatchPolicy):
    name = "adaptive_readback_research"

    def __init__(self, meta, spec, *, tuning=DispatchTuning(),
                 planner=plan_ahu, model_factory=LagResponse):
        super().__init__(meta, spec)
        self.layouts = [(*row[:-1], model_factory(len(row[1]))) for row in self.layouts]
        fields = {name: i for i, name in enumerate(self.field_names)}
        self.flow_readback = [
            fields.get(f"ahs_{row[0]['ahu_id']}_supply_air_flowrate_sensor") for row in self.layouts
        ]
        self.comfort_now = fields.get("comfort_mode_now")
        self.issued = [None] * len(self.layouts)
        self.prediction_error_sum = 0.0
        self.prediction_samples = 0
        self.actual_thermal_sum = 0.0
        self.expected_thermal_sum = 0.0
        self.tuning = tuning
        self.plan_air_handler = planner

    def reset(self):
        super().reset()
        self.issued = [None] * len(getattr(self, "layouts", ()))
        self.prediction_error_sum = self.actual_thermal_sum = self.expected_thermal_sum = 0.0
        self.prediction_samples = 0

    def _fallback(self, obs):
        for row in self.layouts:
            row[-1].forget_transition()
        self.issued = [None] * len(self.layouts)
        self.fallback_steps += 1
        return PIDWaterResetPolicy.get_action(self, obs)

    def get_action(self, obs):
        if (self.water_sensor is None or self.water_temp_idx is None or self.water_pressure_idx is None
                or len(self.layouts) != self.n_ahu or any(x is None for x in self.flow_readback)
                or not np.isfinite(obs).all()):
            return self._fallback(obs)
        water = float(obs[self.water_sensor])
        if not 275 <= water <= 360:
            return self._fallback(obs)
        now = self.comfort_now is not None and obs[self.comfort_now] >= .5
        soon = self.comfort_soon is not None and obs[self.comfort_soon] >= .5
        plans = []
        for i, (ctrl, temps, bands, flows, dampers, reheats, model) in enumerate(self.layouts):
            if any(k is None for k in [ctrl["oat_idx"], ctrl["pressure_idx"],
                                       ctrl["recirc_idx"], *flows, *dampers, *reheats]):
                return self._fallback(obs)
            design = obs[flows]
            outside = float(obs[ctrl["oat_idx"]])
            zone = self._denormalize_zone_temp(obs[temps])
            if np.any(design <= 0) or not 220 < outside < 340:
                return self._fallback(obs)
            low = np.array([obs[j] if j is not None else self.eco_temp_window[0] for j, _ in bands])
            high = np.array([obs[j] if j is not None else self.eco_temp_window[1] for _, j in bands])
            if soon:
                low = np.maximum(low, self.comfort_temp_window[0])
                high = np.minimum(high, self.comfort_temp_window[1])
            if np.any(high - low <= .24):
                return self._fallback(obs)
            previous = self.issued[i]
            applied = (np.zeros_like(zone) if previous is None else
                       previous.delivered(obs[self.flow_readback[i]], water))
            if model.pending_sample is not None:
                old, gap = model.pending_sample
                features = np.column_stack((gap, applied, model.previous_heat))
                pred = np.sum(model.coefficients * features, axis=1)
                self.prediction_error_sum += float(np.abs(zone - old - pred).sum())
                self.prediction_samples += len(zone)
                self.actual_thermal_sum += float(np.abs(applied).sum())
            model.update(zone, applied)
            projected, gain = model.projection(zone, outside, self.tuning.horizon)
            plan = self.plan_air_handler(
                zone, projected, gain, low + .12, high - .12, design, outside,
                water, comfort_weight=1.0 if now or soon else .35,
                water_price=self.tuning.water_price, fan_price=self.tuning.fan_price,
            )
            plans.append((ctrl, dampers, reheats, model, zone, outside, design, plan, gain))
        cont = np.full(self.n_continuous, -1, dtype=np.float32)
        disc = np.zeros(self.n_discrete, dtype=np.int32)
        self.issued = [None] * len(plans)
        max_valve, heat_need = 0.0, 0.0
        for i, (ctrl, dampers, reheats, model, zone, outside, design, plan, gain) in enumerate(plans):
            model.remember(zone, outside)
            if not plan.run:
                continue
            disc[ctrl["run_discrete_idx"]] = 1
            cont[ctrl["temp_idx"]] = (plan.supply_setpoint_k - 295) / 10
            cont[ctrl["pressure_idx"]] = plan.pressure_pa / 1000 - 1
            cont[ctrl["recirc_idx"]] = .4
            cont[dampers] = 2 * plan.damper - 1
            cont[reheats] = 2 * plan.reheat - 1
            supply = min(plan.supply_setpoint_k, .7 * zone.mean() + .3 * outside)
            air = plan.damper * design
            self.issued[i] = IssuedHeat(zone, supply, air, plan.reheat, water)
            self.expected_thermal_sum += float(np.abs(plan.delivered_kw).sum())
            max_valve = max(max_valve, float(plan.reheat.max()))
            heat_need += float(plan.reheat_kw.sum())
        if heat_need > 0:
            disc[self.water_discrete_idx] = 1
            cont[self.water_pressure_idx] = 1
            # Retains a physical tank temperature target, with more headroom
            # when an air handler needs most of the available valve opening.
            cont[self.water_temp_idx] = min(1, 1.7 * max_valve - .55)
        return {"continuous_action": cont, "discrete_action": disc}
