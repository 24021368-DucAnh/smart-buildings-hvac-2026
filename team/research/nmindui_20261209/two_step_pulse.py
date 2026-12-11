"""R14: two-step comparison of minimum heating and a heat-then-coast pulse.

Uses the inherited learned heat model and R04 planner, without extra learner
updates. Predictions are conditional on constant load/weather/water over two
steps. Team 3, AI-assisted; measured gain requires a closed-loop comparison.
"""

import numpy as np

from .policy import Team3HeatBalancePolicy
from .pressure_trim import Team3FlowPreservingPressurePolicy, trim_pressure


class Team3TwoStepPulsePolicy(Team3FlowPreservingPressurePolicy):
    name = "team3_two_step_pulse_r14"

    def __init__(self, building_meta_data, action_spec=None, *, pulse_enabled=True):
        self.pulse_enabled = bool(pulse_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.pulse_eligible = np.zeros(self.nz, dtype=bool)
        self.pulse_evaluations = 0
        self.pulse_selected_plans = 0
        self.pulse_pruned_plans = 0
        self.pulse_predicted_saved_W_steps = 0.0

    def _targets(self, obs, estimate, hour, day):
        low, high, now, engaged = super()._targets(obs, estimate, hour, day)
        self.pulse_eligible = (
            bool(now and engaged and (hour-self.day_start) % 24. >= 1.
                 and (self.day_end-hour) % 24. > 2./12.)
            & (low >= self.comfort[0]) & (high <= self.comfort[1]))
        return low, high, now, engaged

    def _predict(self, group, temperature, mass, load, plan):
        gain, tie = self.gain[group], self.coupling[group]
        conductance = plan['conductance']
        return (temperature+gain*(plan['coil']+conductance*plan['supply']+tie*mass+load))/(            1.+gain*(conductance+tie))

    def _coast_after_first(self, group, first, mass_before, load):
        mass_after=mass_before+self.MASS_RATE*(first-mass_before)
        gain,tie=self.gain[group],self.coupling[group]
        return (first+gain*(load+tie*mass_after))/(1.+gain*tie)

    def _coast_interval(self, group, low, high, mass, load):
        gain,tie=self.gain[group],self.coupling[group]
        denominator=1.+gain*tie
        slope=(1.+gain*tie*self.MASS_RATE)/denominator
        offset=gain*(load+tie*(1.-self.MASS_RATE)*mass)/denominator
        reserve=self.MARGIN_SIGMA*self.noise[group]
        first_low=np.maximum(low,(low+reserve-offset)/slope)
        first_high=np.minimum(high,(high-reserve-offset)/slope)
        return first_low,first_high

    def _return_temperature(self, group, temperature):
        weights=self.last_flow[group]
        return float(np.sum(weights*temperature)/max(np.sum(weights),1e-9))

    def _pump_power(self, heat, supply, water):
        lift=np.maximum(water-supply,1.)
        want=np.maximum(heat,0.)/(self.COIL_WK*lift)
        pressure=float(np.clip(float(want.max())**2*1.03,0.,20.)) if np.any(heat>1.) else 0.
        flow=self.COIL_WK/(4180.*1000.)*float(np.minimum(want,np.sqrt(pressure)).sum())
        return 1e5*pressure*flow/.98

    def _marginal_pump_power(self, group, plan, outside, water):
        if self.applied:
            heat=np.array(self.applied[-1][2],copy=True)
            supply=np.array(self.applied[-1][1],copy=True)
        else:
            heat=np.zeros(self.nz)
            supply=np.full(self.nz,outside)
        heat[group]=0.
        others=self._pump_power(heat,supply,water)
        heat[group]=plan['coil']
        supply[group]=plan['supply']
        return max(0.,self._pump_power(heat,supply,water)-others)

    def _power_proxy(self, group, plan, back, outside, water):
        if not plan['run']:
            return 0.
        pressure=plan['pressure']
        if self.pressure_trim_enabled:
            pressure,_=trim_pressure(pressure,plan['damper'],floor_pa=self.PRESSURE_FLOOR)
        air=float(plan['conductance'].sum())
        fan=air/self.AIR_WK*pressure/self.FAN_EFFICIENCY*(2.-plan['recirc'])
        mixed=plan['recirc']*back+(1.-plan['recirc'])*outside
        chiller=air*max(mixed-float(plan['supply'][0]),0.)/self.COOLING_COP
        pump=self._marginal_pump_power(group,plan,outside,water)
        return self.ELECTRIC_WEIGHT*(fan+chiller+pump)+float(plan['coil'].sum())

    def _next_baseline_cost(self, group, temperature, mass, low, high, load,
                            outside, water, max_flow, first_plan):
        previous=self.last_flow
        moving=first_plan['conductance']/self.AIR_WK
        if np.any(moving>0.):
            self.last_flow=previous.copy()
            self.last_flow[group]=np.where(moving>0.,moving,1e-3)
        try:
            plan=Team3HeatBalancePolicy._dispatch(
                self,group,temperature,low,high,load,mass,outside,water,max_flow,True)
            back=self._return_temperature(group,temperature)
            return self._power_proxy(group,plan,back,outside,water)
        finally:
            self.last_flow=previous

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        args=(group,temp,low,high,load,mass,outside,water,max_flow,engaged)
        if not self.pulse_enabled:
            return super()._dispatch(*args)
        # Hypothetical plans bypass accounting; count only the selected plan.
        base=Team3HeatBalancePolicy._dispatch(self,*args)
        eligible=self.pulse_eligible[group]
        if (not engaged or not base['run'] or not np.any(eligible)
                or float(base['coil'].sum())<=1. or base['miss']>1e-8):
            return self._trim_selected_plan(base,max_flow)
        self.pulse_evaluations+=1
        reserve=self.MARGIN_SIGMA*self.noise[group]
        first_low,first_high=self._coast_interval(group,low,high,mass,load)
        # Invert the positive affine OFF model before any extra planner query.
        if np.any(first_low>first_high+1e-8):
            self.pulse_pruned_plans+=1
            return self._trim_selected_plan(base,max_flow)
        pulse=Team3HeatBalancePolicy._dispatch(
            self,group,temp,first_low,first_high,load,mass,outside,water,max_flow,True)
        first=self._predict(group,temp,mass,load,pulse)
        second=self._coast_after_first(group,first,mass,load)
        within=((first>=low-1e-8)&(first<=high+1e-8)
                &(second>=low+reserve-1e-8)&(second<=high-reserve+1e-8)).all()
        if not pulse['run'] or not within:
            return self._trim_selected_plan(base,max_flow)
        after=self._predict(group,temp,mass,load,base)
        next_mass=mass+self.MASS_RATE*(after-mass)
        back=self._return_temperature(group,temp)
        base_cost=(self._power_proxy(group,base,back,outside,water)
                   +self._next_baseline_cost(group,after,next_mass,low,high,load,
                                            outside,water,max_flow,base))
        pulse_cost=self._power_proxy(group,pulse,back,outside,water)
        if pulse['run'] and within and pulse_cost+1e-7<base_cost:
            self.pulse_selected_plans+=1
            self.pulse_predicted_saved_W_steps+=base_cost-pulse_cost
            return self._trim_selected_plan({**pulse, 'miss': 0.},max_flow)
        return self._trim_selected_plan(base,max_flow)

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                "pulse_evaluations":self.pulse_evaluations,
                "pulse_selected_plans":self.pulse_selected_plans,
                "pulse_pruned_plans":self.pulse_pruned_plans,
                "pulse_predicted_saved_W_steps":self.pulse_predicted_saved_W_steps}
