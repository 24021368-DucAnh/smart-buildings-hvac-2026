from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest

from smart_buildings import evaluate
from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy


@pytest.fixture(scope="module")
def building():
    path = Path("smart_buildings/training_scenarios/building_train_4/phoenix_8")
    env = evaluate.load_hybrid_environment(path / "config.gin")
    env.metrics_path = None
    obs, _ = env.reset(seed=0)
    return evaluate.create_building_meta_data(env, path), env.action_spec(), obs, tuple(env.action_names)


def research(building, **kwargs):
    from team_tools.b05_precool import PIDWaterPrecoolResearchPolicy

    meta, spec, observation, action_names = building
    kwargs.setdefault('action_names', action_names)
    return PIDWaterPrecoolResearchPolicy(meta, spec, **kwargs), observation.copy()


def temperatures(policy, obs, first=297.25):
    for idx, ctrl in enumerate(policy.ahu_controllers):
        kelvin = first if idx == 0 else 296.0
        obs[ctrl["zone_obs_indices"]] = (
            kelvin - policy.zone_air_temperature_sensor_mean
        ) / policy.zone_air_temperature_sensor_std


def prestart(policy, obs, n=6):
    now = policy.field_names.index("comfort_mode_now")
    soon = policy.field_names.index("comfort_mode_soon")
    obs[now], obs[soon] = 0, 0
    policy.get_action(obs)
    obs[soon] = 1
    for _ in range(n):
        result = policy.get_action(obs)
        assert not result["discrete_action"].any()


def test_default_off_matches_pid_water_over_entire_window(building):
    policy, obs = research(building)
    stock = PIDWaterResetPolicy(*building[:2])
    temperatures(policy, obs)
    soon = policy.field_names.index("comfort_mode_soon")
    now = policy.field_names.index("comfort_mode_now")
    obs[now] = 0
    for i in range(16):
        obs[soon] = 1 <= i < 13
        expected, actual = stock.get_action(obs), policy.get_action(obs)
        for key in expected:
            np.testing.assert_array_equal(actual[key], expected[key])


def test_enabled_changes_only_ahu_zero_to_one_and_copies_action(building):
    policy, obs = research(building, enabled=True, verified_minimum_airflow=True)
    temperatures(policy, obs)
    prestart(policy, obs)
    base = PIDWaterResetPolicy.get_action(policy, obs)
    candidate = policy.adjust(obs, base)
    np.testing.assert_array_equal(candidate["continuous_action"], base["continuous_action"])
    assert not np.shares_memory(candidate["continuous_action"], base["continuous_action"])
    assert not np.shares_memory(candidate["discrete_action"], base["discrete_action"])
    assert candidate["continuous_action"].dtype == np.float32
    assert candidate["discrete_action"].dtype == np.int32
    assert np.flatnonzero(base["discrete_action"] != candidate["discrete_action"]).tolist() == [policy.ahu_controllers[0]["run_discrete_idx"]]
    assert not base["discrete_action"].any()
    assert candidate["discrete_action"][policy.water_discrete_idx] == 0


def test_enabled_stops_after_six_steps_and_reset_needs_a_new_edge(building):
    policy, obs = research(building, enabled=True, verified_minimum_airflow=True)
    temperatures(policy, obs)
    prestart(policy, obs)
    for _ in range(6):
        assert policy.get_action(obs)["discrete_action"][0] == 1
    assert policy.get_action(obs)["discrete_action"][0] == 0
    policy.reset()
    for _ in range(14):
        assert policy.get_action(obs)["discrete_action"][0] == 0


@pytest.mark.parametrize("condition", ["single_hot", "cold_room", "nan", "reheat", "supply", "pressure", "comfort", "invalid_flag", "no_airflow_confirmation"])
def test_falls_back_when_conditions_are_incompatible(building, condition):
    policy, obs = research(building, enabled=True, verified_minimum_airflow=condition!="no_airflow_confirmation")
    temperatures(policy, obs)
    prestart(policy, obs)
    ctrl = policy.ahu_controllers[0]
    zone = ctrl["zone_obs_indices"][0]
    base = PIDWaterResetPolicy.get_action(policy, obs)
    norm = lambda value: (value-policy.zone_air_temperature_sensor_mean)/policy.zone_air_temperature_sensor_std
    if condition == "single_hot":
        temperatures(policy, obs, 296.5)
        obs[zone] = norm(297.5)
    elif condition == "cold_room":
        obs[zone] = norm(293.5)
    elif condition == "nan":
        obs[zone] = np.nan
    elif condition == "reheat":
        base["continuous_action"][ctrl["zones"][0][2]["reheat_valve_percentage_command"]] = 0
    elif condition == "supply":
        base["continuous_action"][ctrl["temp_idx"]] = 0
    elif condition == "pressure":
        base["continuous_action"][ctrl["pressure_idx"]] = 0
    elif condition == "comfort":
        obs[policy.field_names.index("comfort_mode_now")] = 1
    elif condition == "invalid_flag":
        obs[policy.field_names.index("comfort_mode_soon")] = 0.5
    assert policy.adjust(obs, base) is base


def test_does_not_change_run_bit_if_physical_slots_are_reordered(building):
    names = list(building[3])
    ahu = names.index("ahs_ahu_1_supervisor_run_command")
    pump = max(i for i, field in enumerate(names) if "supervisor_run_command" in field)
    names[ahu], names[pump] = names[pump], names[ahu]
    policy, obs = research(building, enabled=True, verified_minimum_airflow=True, action_names=names)
    temperatures(policy, obs)
    prestart(policy, obs)
    assert not policy.get_action(obs)["discrete_action"].any()


def test_missing_physical_action_names_prevents_intervention(building):
    policy, obs = research(building, enabled=True, verified_minimum_airflow=True, action_names=())
    temperatures(policy, obs)
    prestart(policy, obs)
    assert not policy.get_action(obs)["discrete_action"].any()


def test_does_not_activate_with_swapped_continuous_slots(building):
    names = list(building[3])
    first = names.index("ahs_ahu_1_supply_air_temperature_setpoint")
    second = names.index("ahs_ahu_2_supply_air_temperature_setpoint")
    names[first], names[second] = names[second], names[first]
    policy, obs = research(building, enabled=True, verified_minimum_airflow=True, action_names=names)
    temperatures(policy, obs)
    prestart(policy, obs)
    assert not policy.get_action(obs)["discrete_action"].any()


def test_reheat_minimum_must_be_physically_closed(building):
    meta, spec, obs, names = building
    modified = deepcopy(meta)
    modified["action_normalization_metadata"]["reheat_valve_percentage_command"]["min_native_value"] = 0.1
    policy, obs = research((modified, spec, obs, names), enabled=True, verified_minimum_airflow=True)
    temperatures(policy, obs)
    prestart(policy, obs)
    assert not policy.get_action(obs)["discrete_action"].any()
