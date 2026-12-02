"""DEV candidate with per-zone adaptive demand and shared-AHU dispatch."""

import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from team_tools.hvac_thermal_dispatch import plan_air_handler
from team_tools.hvac_zone_response import ZoneResponse


class AdaptiveDispatchPolicy(PIDWaterResetPolicy):
    name = "adaptive_dispatch_research"

    def __init__(self, meta, spec):
        super().__init__(meta, spec)
        fields = {name: i for i, name in enumerate(self.field_names)}
        self.water_sensor = fields.get("hws_supply_water_temperature_sensor")
        self.comfort_soon = fields.get("comfort_mode_soon")
        self.layouts = []
        for ctrl in self.ahu_controllers:
            if not ctrl["zones"]:
                continue
            names, temp, actions = zip(*ctrl["zones"])
            self.layouts.append((
                ctrl, np.array(temp), [self._sensor_band_indices[n] for n in names],
                [fields.get(n + "_supply_air_flowrate_setpoint") for n in names],
                [a.get("supply_air_damper_percentage_command") for a in actions],
                [a.get("reheat_valve_percentage_command") for a in actions],
                ZoneResponse(len(names)),
            ))
        self.fallback_steps = 0

    def reset(self):
        super().reset()
        self._water_integral = 0.0
        for layout in getattr(self, "layouts", ()):
            layout[-1].reset()
        self.fallback_steps = 0

    def _fallback(self, obs):
        for layout in self.layouts:
            layout[-1].previous = None
        self.fallback_steps += 1
        return super().get_action(obs)

    def get_action(self, obs):
        if (self.water_sensor is None or self.water_temp_idx is None
                or self.water_pressure_idx is None or len(self.layouts) != self.n_ahu
                or not np.isfinite(obs).all()):
            return self._fallback(obs)
        water_k = float(obs[self.water_sensor])
        if not 275 <= water_k <= 360:
            return self._fallback(obs)
        plans = []
        for ctrl, temps, bands, flows, dampers, reheats, model in self.layouts:
            if any(i is None for i in [ctrl["oat_idx"], ctrl["pressure_idx"],
                                       ctrl["recirc_idx"], *flows, *dampers, *reheats]):
                return self._fallback(obs)
            flow = obs[flows]
            outside = float(obs[ctrl["oat_idx"]])
            if np.any(flow <= 0) or not 220 < outside < 340:
                return self._fallback(obs)
            zone = self._denormalize_zone_temp(obs[temps])
            low = np.array([obs[i] if i is not None else self.eco_temp_window[0] for i, _ in bands])
            high = np.array([obs[i] if i is not None else self.eco_temp_window[1] for _, i in bands])
            if np.any(low >= high):
                return self._fallback(obs)
            if self.comfort_soon is not None and obs[self.comfort_soon] >= .5:
                low = np.maximum(low, self.comfort_temp_window[0])
                high = np.minimum(high, self.comfort_temp_window[1])
                if np.any(low >= high):
                    return self._fallback(obs)
            model.update(zone)
            demand = model.demand(zone, outside, low + .15, high - .15)
            plan = plan_air_handler(zone, demand, flow, outside, water_k=water_k)
            plans.append((ctrl, dampers, reheats, model, zone, outside, plan))
        cont = np.full(self.n_continuous, -1, dtype=np.float32)
        disc = np.zeros(self.n_discrete, dtype=np.int32)
        peak_valve = 0.0
        for ctrl, dampers, reheats, model, zone, outside, plan in plans:
            model.remember(zone, outside, plan.delivered_kw)
            if not plan.run:
                continue
            disc[ctrl["run_discrete_idx"]] = 1
            cont[ctrl["temp_idx"]] = (plan.supply_setpoint_k - 295) / 10
            cont[ctrl["pressure_idx"]] = plan.pressure_pa / 1000 - 1
            cont[ctrl["recirc_idx"]] = .4
            supply = min(plan.supply_setpoint_k, .7 * zone.mean() + .3 * outside)
            valve = np.clip(plan.reheat_kw / max(.56 * (water_k - supply), .001), 0, 1)
            cont[dampers] = 2 * plan.damper - 1
            cont[reheats] = 2 * valve - 1
            peak_valve = max(peak_valve, float(valve.max()))
        if peak_valve > 0:
            disc[self.water_discrete_idx] = 1
            cont[self.water_pressure_idx] = 1
            cont[self.water_temp_idx] = min(1, 2 * peak_valve - .5)
        return {"continuous_action": cont, "discrete_action": disc}
