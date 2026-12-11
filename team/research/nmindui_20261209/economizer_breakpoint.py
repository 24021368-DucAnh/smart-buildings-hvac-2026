"""R12: add mixed-air breakpoints to R04's existing dispatch candidates.

The mixed-air equation is inherited from the public simulator and its PID
economizer baseline. Grid endpoints remain available. Team 3, AI-assisted.
"""

import numpy as np

from .pressure_trim import Team3FlowPreservingPressurePolicy


class Team3EconomizerBreakpointPolicy(Team3FlowPreservingPressurePolicy):
    name = "team3_economizer_breakpoint_r12"

    def __init__(self, building_meta_data, action_spec=None, *, breakpoint_enabled=True):
        self.breakpoint_enabled = bool(breakpoint_enabled)
        super().__init__(building_meta_data, action_spec)

    def reset(self):
        super().reset()
        self.breakpoint_evaluations = 0
        self.breakpoint_added_rows = 0
        self.breakpoint_selected_plans = 0

    def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
        args = (group,temp,low,high,load,mass,outside,water,max_flow,engaged)
        weights = self.last_flow[group]
        back = float(np.sum(weights*temp)/max(np.sum(weights),1e-9))
        if not self.breakpoint_enabled or not engaged or abs(back-outside) < 1e-6:
            return super()._dispatch(*args)
        r = (self.SETPOINTS-outside)/(back-outside)
        valid = ((r > 0.) & (r < self.RECIRCULATION_CAP)
                 & ~np.isclose(r[:,None],self.RECIRCULATIONS[None,:],rtol=0,atol=1e-8).any(axis=1))
        if not np.any(valid):
            return super()._dispatch(*args)
        new_s, new_r = self.SETPOINTS[valid], r[valid]
        old = self.grid_p,self.grid_s,self.grid_r
        self.grid_p = np.concatenate((old[0],np.repeat(self.PRESSURES,new_s.size)))
        self.grid_s = np.concatenate((old[1],np.tile(new_s,self.PRESSURES.size)))
        self.grid_r = np.concatenate((old[2],np.tile(new_r,self.PRESSURES.size)))
        self.breakpoint_evaluations += 1
        self.breakpoint_added_rows += self.grid_p.size-old[0].size
        try:
            plan = super()._dispatch(*args)
        finally:
            self.grid_p,self.grid_s,self.grid_r = old
        if plan['run'] and np.any(np.isclose(plan['recirc'],new_r,rtol=0,atol=1e-8)):
            self.breakpoint_selected_plans += 1
        return plan

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                "breakpoint_evaluations":self.breakpoint_evaluations,
                "breakpoint_added_rows":self.breakpoint_added_rows,
                "breakpoint_selected_plans":self.breakpoint_selected_plans}
