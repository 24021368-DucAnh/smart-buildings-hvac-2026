"""Public-metadata observables for an envelope heat-loss prior."""

import numpy as np
from scipy.ndimage import distance_transform_edt

from smart_buildings.smart_control.simulator.building_utils import construct_building_data_types


def exposure_by_room(floor_plan, zone_map):
    """Return the fraction of each room's cells within two cells of exterior wall."""
    if floor_plan is None or zone_map is None:
        return {}
    room, walls, *_ = construct_building_data_types(floor_plan, zone_map)
    exposed = distance_transform_edt(walls == 0) <= 2.
    result = {}
    for name, points in room.items():
        if name.startswith("room_") and points:
            cells = np.asarray(points, dtype=int)
            result[name] = (len(cells), float(exposed[cells[:, 0], cells[:, 1]].mean()))
    return result


def leave_building_out(records):
    """Fit positive envelope slopes on all other buildings before each check."""
    cases = sorted({r["case"] for r in records})
    checks = []
    for case in cases:
        train = [r for r in records if r["case"] != case]
        test = [r for r in records if r["case"] == case]
        if not train or not test:
            continue
        x = np.array([r["exposure"] for r in train])
        y = np.array([r["leak"] for r in train])
        slope = max(0., float(np.dot(x - x.mean(), y - y.mean()) /
                              max(np.dot(x - x.mean(), x - x.mean()), 1e-9)))
        intercept = max(0., float(np.mean(y - slope * x)))
        target = np.array([r["leak"] for r in test])
        predicted = intercept + slope * np.array([r["exposure"] for r in test])
        errors = [np.abs(row - target).mean() for row in (.015, np.median(y), predicted)]
        checks.append(dict(case=case, zones=len(test), intercept=intercept, slope=slope,
                           fixed_mae=float(errors[0]), train_median_mae=float(errors[1]),
                           exposure_mae=float(errors[2])))
    return checks
