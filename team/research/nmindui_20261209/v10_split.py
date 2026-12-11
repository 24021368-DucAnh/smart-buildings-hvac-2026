"""Team 3 attribution experiment on elreyleon's V10, Apache-2.0.

The six observer settings affect state estimation and therefore also dispatch.
The complementary settings control targets, scheduling and plant commands.
The external values are unchanged. AI-assisted.
"""
from .pressure_trim import trim_pressure

OBSERVER = frozenset({
    'DISTURBANCE_RATE', 'GAIN_RATE', 'GAIN_STEP_W_PER_M2',
    'MASS_RATE', 'MASS_W_PER_M2K', 'ZONE_J_PER_M2K',
})


def split_policy(external_policy, block):
    if block not in {'observer', 'decision', 'both', 'neither'}:
        raise ValueError(block)

    class SplitPolicy(external_policy):
        def _set_constants(self, values):
            keep = {key: value for key, value in values.items()
                    if block == 'both' or (block == 'observer' and key in OBSERVER)
                    or (block == 'decision' and key not in OBSERVER)}
            super()._set_constants(keep)

        def reset(self):
            super().reset()
            self.trim_count = 0
            # Restore first-episode behavior when an instance is reused.
            self.regime = 'mild'
            self._set_constants(self.sets['mild'])
            self._last_action = None
            self.last_action = None
            if hasattr(self, '_sanitize'):
                for key in self._sanitize.fixes:
                    self._sanitize.fixes[key] = 0
            self.controller_errors = 0

        def _dispatch(self, *args):
            plan = super()._dispatch(*args)
            if plan['run']:
                pressure, dampers = trim_pressure(plan['pressure'], plan['damper'],
                                                   floor_pa=self.PRESSURE_FLOOR)
                if pressure < plan['pressure']:
                    self.trim_count += 1
                    return {**plan, 'pressure': pressure, 'damper': dampers}
            return plan

    return SplitPolicy
