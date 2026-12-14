"""Shared synthetic building fixtures for controller unit tests."""

import numpy as np

from smart_buildings.smart_control.utils.bounded_action_normalizer import BoundedActionNormalizer

DAMPER = "supply_air_damper_percentage_command"
VALVE = "reheat_valve_percentage_command"
PRESSURE = "supply_air_static_pressure_setpoint"


def make_layout(groups, *, different_normalizers=False):
    """Build minimal valid building metadata and an initial observation vector."""
    zone_count = sum(map(len, groups))
    ahu_count = len(groups)
    zone_names = [f"VAV_{i}" for i in range(1, zone_count + 1)]
    ahu_names = [f"ahu_{i}" for i in range(1, ahu_count + 1)]
    water_slot = 3 * ahu_count
    pressure_slot = water_slot + 1
    vav_offset = pressure_slot + 1

    normalizers = {
        DAMPER: (
            BoundedActionNormalizer(0.0, 1.0, -0.8, 0.9)
            if different_normalizers
            else BoundedActionNormalizer(0.0, 1.0)
        ),
        **{
            f"{ahu}_{PRESSURE}": (
                BoundedActionNormalizer(0.0, 2400.0 + 100.0 * i, -0.9, 0.9)
                if different_normalizers
                else BoundedActionNormalizer(0.0, 2000.0)
            )
            for i, ahu in enumerate(ahu_names)
        },
    }
    meta = {
        "n_continuous_action": vav_offset + 2 * zone_count,
        "n_discrete_action": ahu_count + 1,
        "observation_field_names": (
            [f"{zone}_zone_air_temperature_sensor" for zone in zone_names]
            + [f"ahs_{ahu}_outside_air_temperature_sensor" for ahu in ahu_names]
            + ["hws_supply_water_temperature_sensor", "comfort_mode_now", "num_occupants"]
            + [f"{zone}_supply_air_flowrate_setpoint" for zone in zone_names]
        ),
        "zone_action_indices": {
            zone: {DAMPER: vav_offset + 2 * i, VALVE: vav_offset + 2 * i + 1}
            for i, zone in enumerate(zone_names)
        },
        "ahu_zone_assignments": {
            ahu: [f"room_{i}" for i in group]
            for ahu, group in zip(ahu_names, groups, strict=True)
        },
        "temp_indices": list(range(0, 3 * ahu_count, 3)),
        "pressure_indices": [*range(1, 3 * ahu_count, 3), pressure_slot],
        "recirculation_indices": list(range(2, 3 * ahu_count, 3)),
        "water_indices": [water_slot],
        "comfort_temp_window": [293.15, 297.15],
        "morning_start_hour": 6,
        "evening_start_hour": 19,
        "action_normalization_metadata": {
            name: {
                "min_native_value": norm.min_native_value,
                "max_native_value": norm.max_native_value,
                "min_normalized_value": norm.min_normalized_value,
                "max_normalized_value": norm.max_normalized_value,
            }
            for name, norm in normalizers.items()
        },
    }
    rated_flows = np.linspace(1.7, 2.3, zone_count, dtype=np.float32)
    temps = [291.0, *([295.0] * (zone_count - 1))]
    if ahu_count > 1:
        temps[groups[1][0] - 1] = 291.5
    obs = np.array(
        temps + [260.0] * ahu_count + [332.0, 1.0, zone_count] + rated_flows.tolist(),
        dtype=np.float32,
    )
    return meta, obs, normalizers


def morning_obs(hour=4.5):
    meta, obs, _ = make_layout([[1, 2], [3]])
    meta["observation_field_names"] += ["hod_sin_000", "hod_cos_000", "dow_sin_000", "dow_cos_000"]
    obs[:3] = [287.0, 288.0, 280.0]
    obs[6:8] = 0.0
    clock = [np.sin(hour * np.pi / 12.0), np.cos(hour * np.pi / 12.0), 0.0, 1.0]
    return meta, np.r_[obs, clock].astype(np.float32)


def closing_obs(minutes_left, end=19):
    meta, obs = morning_obs(end - minutes_left / 60.0)
    meta["evening_start_hour"] = end
    meta["observation_field_names"].append("comfort_mode_soon")
    obs[6:8] = 1.0
    return meta, np.r_[obs, 0.0].astype(np.float32)


def assert_equal_actions(a, b):
    for key in ("continuous_action", "discrete_action"):
        np.testing.assert_array_equal(a[key], b[key])
