"""Separate occupancy innovations from the thermal model used by dispatch.

Both observers receive the same issued airflow, supply and coil estimates.
Only the secondary observer's innovation and sensitivity enter occupancy sensing.
The inferred occupancy and release ledger remain single-valued.
"""
import numpy as np
from .v10_split import split_policy


def independent_observer_policy(external_policy, planner, sensor):
    if planner not in ('neither','observer') or sensor not in ('neither','observer'):
        raise ValueError('expected R04 or transferred thermal observer')
    primary = split_policy(external_policy, planner)
    secondary = split_policy(external_policy, sensor)

    class IndependentObserverPolicy(primary):
        def __init__(self, meta, action_spec, *, independent_enabled=True):
            self.occupancy_observer = None
            super().__init__(meta, action_spec)
            if independent_enabled and planner != sensor:
                self.occupancy_observer = secondary(meta, action_spec)

        def reset(self):
            super().reset()
            if self.occupancy_observer is not None:
                self.occupancy_observer.reset()
            self.independent_sense_steps = 0

        def _observe(self, reading):
            super()._observe(reading)
            if self.occupancy_observer is not None:
                self.occupancy_observer._observe(reading)

        def _sense(self, obs):
            shadow = self.occupancy_observer
            if shadow is None:
                return super()._sense(obs)
            original = self.innovation, self.sensitivity
            try:
                self.innovation, self.sensitivity = shadow.innovation, shadow.sensitivity
                self.independent_sense_steps += int(self.innovation is not None)
                return super()._sense(obs)
            finally:
                self.innovation, self.sensitivity = original

        def _decide(self, obs):
            action = super()._decide(obs)
            shadow = self.occupancy_observer
            if shadow is not None:
                reading = shadow.seen
                estimate = reading
                if shadow.applied:
                    prior = shadow.applied[-1]
                    forecast = shadow._step_model(reading,prior,shadow._mode_load(prior[3]))
                    estimate = np.clip(forecast,reading-6.,reading+6.)
                mass = shadow.mass + shadow.MASS_RATE*(estimate-shadow.mass)
                conductance,supply,heat,mode,_ = self.applied[-1]
                shadow.applied.append((conductance,supply,heat,mode,mass))
                del shadow.applied[:-4]
                shadow.k += 1
            return action

        def experiment_diagnostics(self):
            return dict(super().experiment_diagnostics(),independent_sense_steps=self.independent_sense_steps)

    return IndependentObserverPolicy
