"""Cold-start leakage priors for the unified DEV controller."""

import numpy as np

from team_tools.hvac_geometry_prior import exposure_by_room
from team_tools.hvac_response_kernel import FastLagResponse
from team_tools.hvac_unified_policy import UnifiedDispatchPolicy
from team_tools.hvac_zone_response import ZoneResponse


def room_prior(vavs, geometry, profile):
    coeff = []
    for vav in vavs:
        data = geometry.get(vav.replace("VAV_", "room_", 1))
        value = profile["median"] if data is None else profile["intercept"] + profile["slope"] * data[1]
        coeff.append(value)
    return np.clip(coeff, 0., .1)


class PriorZoneResponse(ZoneResponse):
    def __init__(self, prior):
        self.prior = np.asarray(prior, dtype=float).copy()
        super().__init__(len(self.prior))

    def reset(self):
        super().reset()
        self.coefficients[:, 0] = self.prior

    def demand(self, temperature, outside, low, high):
        temp = np.asarray(temperature, dtype=float)
        leakage = np.where(self.accepted >= 12, self.coefficients[:, 0], self.prior)
        gain = np.where(self.control_samples >= 12, self.coefficients[:, 1], .25)
        projected = temp + 3 * leakage * (np.asarray(outside) - temp)
        return (np.clip(projected, low, high) - projected) / (3 * gain)


class PriorLagResponse(FastLagResponse):
    def __init__(self, prior):
        self.prior = np.asarray(prior, dtype=float).copy()
        super().__init__(len(self.prior))

    def reset(self):
        super().reset()
        self.coefficients[:, 0] = self.prior


class PriorDispatchPolicy(UnifiedDispatchPolicy):
    def __init__(self, meta, spec, *, profile, geometry_enabled):
        super().__init__(meta, spec)
        geometry = (exposure_by_room(meta.get("floor_plan"), meta.get("zone_map"))
                    if geometry_enabled else {})
        for controller, model in ((self.cold, PriorZoneResponse), (self.normal, PriorLagResponse)):
            controller.layouts = [
                (*layout[:-1], model(room_prior([vav for vav, *_ in layout[0]["zones"]],
                                               geometry, profile)))
                for layout in controller.layouts
            ]
