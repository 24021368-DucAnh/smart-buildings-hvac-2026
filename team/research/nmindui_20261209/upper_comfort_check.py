"""Check the proposed air-handler action against an independent warm-side forecast."""
import numpy as np
from .independent_observer import independent_observer_policy


def upper_check_policy(external_policy):
    dual = independent_observer_policy(external_policy, 'observer', 'neither')

    class UpperCheck(dual):
        def __init__(self, meta, spec, *, enabled=True):
            super().__init__(meta, spec, independent_enabled=enabled)

        def reset(self):
            super().reset()
            self.warm_checks = self.warm_changes = 0

        def _sense(self, obs):
            # Keep the primary estimator and its original occupancy inference.
            return super(dual, self)._sense(obs)

        def _decide(self, obs):
            self.occupied_now = self.count_col is not None and obs[self.count_col] > 0
            self.current_mode = self.now_col is None or obs[self.now_col] > 0.5
            return super()._decide(obs)

        def _dispatch(self, group, temp, low, high, load, mass, outside, water, max_flow, engaged):
            dispatch = super()._dispatch
            tail = (load, mass, outside, water, max_flow, engaged)
            trims_before = self.trim_count
            initial = dispatch(group, temp, low, high, *tail)
            shadow = self.occupancy_observer
            if shadow is None or not engaged or not self.occupied_now:
                return initial
            est = shadow.seen
            if shadow.applied:
                prior = shadow.applied[-1]
                est = np.clip(shadow._step_model(est, prior, shadow._mode_load(prior[3])), est-6., est+6.)
            shadow_mass = shadow.mass + shadow.MASS_RATE * (est-shadow.mass)
            def forecast(model, temperatures, masses, loads, plan):
                gain, tie = model.gain[group], model.coupling[group]
                cond = plan['conductance']
                return (temperatures + gain*(plan['coil'] + cond*plan['supply'] + tie*masses + loads))/(1+gain*(cond+tie))
            def predictions(plan):
                return (forecast(self,temp,mass,load,plan),
                        forecast(shadow,est[group],shadow_mass[group],shadow._mode_load(self.current_mode)[group],plan))
            lower, upper = np.minimum(low,self.comfort[0]), np.maximum(high,self.comfort[1])
            primary, other = predictions(initial)
            excess = np.where(primary <= upper, np.maximum(other-upper,0.), 0.)
            if not np.any(excess):
                return initial
            self.warm_checks += 1
            initial_trims = self.trim_count
            self.trim_count = trims_before
            alternative = dispatch(group,temp,low,np.maximum(low,high-excess),*tail)
            p2, s2 = predictions(alternative)
            def miss(x):
                return (np.maximum(lower-x,0.)+np.maximum(x-upper,0.)).sum()
            if miss(p2)<=miss(primary) and miss(s2)<miss(other):
                self.warm_changes += 1
                return alternative
            self.trim_count = initial_trims
            return initial

        def experiment_diagnostics(self):
            return dict(super().experiment_diagnostics(),warm_checks=self.warm_checks,warm_changes=self.warm_changes)
    return UpperCheck
