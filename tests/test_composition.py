"""Kiem tra ghep module qua get_action/reset. Co su ho tro cua AI."""
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from test_contract import building_case
from team.policy.action_validator import ContractError
from team.policy.composer import PolicyComposer


class Base:
    def __init__(self, metadata, spec):
        self.shape = {key: value.shape for key, value in spec.items()}
        self.calls = 0

    def get_action(self, obs):
        self.calls += 1
        return {
            "continuous_action": np.full(self.shape["continuous_action"], .125 * self.calls, dtype=np.float32),
            "discrete_action": np.ones(self.shape["discrete_action"], dtype=np.int32),
        }


class Module:
    def __init__(self, metadata, config):
        self.config = config
        self.action_slots = config["slots"]
        self.calls = 0

    def reset(self):
        self.calls = 0

    def adjust(self, obs, action, ctx):
        self.calls += 1
        result = {key: value.copy() for key, value in action.items()}
        key = self.config.get("key", "continuous_action")
        result[key][self.config["index"]] = self.config.get("value", .25)
        return result


def module_config(index, key="continuous_action", value=.25):
    return {"index": index, "key": key, "value": value, "slots": {
        "continuous_action": {index} if key == "continuous_action" else set(),
        "discrete_action": {index} if key == "discrete_action" else set(),
    }}


@pytest.mark.parametrize("counts", [(1, 1), (2, 2)])
def test_all_flags_off_matches_base_bit_for_bit(counts):
    meta, spec, _ = building_case(*counts)
    base = Base(meta, spec)
    def disabled_factory(*args):
        raise AssertionError("Disabled module was initialized")
    composer = PolicyComposer(meta, spec, base_factory=Base, module_factories={"A": disabled_factory})
    obs = np.zeros(4)
    for _ in range(3):
        actual = composer.get_action(obs)
        expected = base.get_action(obs)
        for key in expected:
            assert actual[key].tobytes() == expected[key].tobytes()


def test_composition_order_is_A_then_C_then_B():
    meta, spec, _ = building_case()
    observed = []
    class Ordered(Module):
        def adjust(self, obs, action, ctx):
            observed.append(self.config["owner"])
            if self.config["owner"] == "C":
                assert action["continuous_action"][8] == np.float32(.25)
            if self.config["owner"] == "B":
                assert action["continuous_action"][0] == np.float32(.5)
            return super().adjust(obs, action, ctx)
    configs = {"A": module_config(8), "C": module_config(0, value=.5), "B": module_config(0, "discrete_action", 0)}
    for owner, config in configs.items():
        config["owner"] = owner
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=True, enable_b=True, enable_c=True,
                              module_factories={owner: Ordered for owner in configs}, module_configs=configs)
    result = composer.get_action(np.zeros(4))
    assert observed == ["A", "C", "B"]
    assert result["discrete_action"][0] == 0


def test_C_off_preserves_A_output_without_initializing_C():
    meta, spec, _ = building_case()
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                              module_factories={"A": Module}, module_configs={"A": module_config(8)})
    result = composer.get_action(np.zeros(4))
    assert result["continuous_action"][8] == np.float32(.25)
    assert result["continuous_action"][0] == np.float32(.125)


@pytest.mark.parametrize("target", ["action", "observation", "context"])
def test_modules_cannot_mutate_step_inputs(target):
    meta, spec, _ = building_case()
    class Mutating(Module):
        def adjust(self, obs, action, ctx):
            if target == "action":
                action["continuous_action"][8] = .5
            elif target == "observation":
                obs[0] = 42
            else:
                ctx["enable_a"] = False
            return action
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                              module_factories={"A": Mutating}, module_configs={"A": module_config(8)})
    obs = np.zeros(4)
    with pytest.raises(ContractError):
        composer.get_action(obs)
    np.testing.assert_array_equal(obs, np.zeros(4))


def test_metadata_is_immutable_at_module_initialization():
    meta, spec, _ = building_case()
    class Mutating(Module):
        def __init__(self, metadata, config):
            metadata["temp_indices"][0] = 8
    with pytest.raises(ContractError):
        PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                       module_factories={"A": Mutating}, module_configs={"A": module_config(8)})
    assert meta["temp_indices"] == [0, 3]


def test_wrong_declared_and_actual_owner_slots_are_rejected():
    meta, spec, _ = building_case()
    with pytest.raises(ContractError):
        PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                       module_factories={"A": Module}, module_configs={"A": module_config(0)})
    class WrongSlot(Module):
        def adjust(self, obs, action, ctx):
            result = {key: value.copy() for key, value in action.items()}
            result["continuous_action"][0] = .5
            return result
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                              module_factories={"A": WrongSlot}, module_configs={"A": module_config(8)})
    with pytest.raises(ContractError):
        composer.get_action(np.zeros(4))


def test_reset_restarts_base_and_module_state():
    meta, spec, _ = building_case()
    class Stateful(Module):
        def adjust(self, obs, action, ctx):
            result = super().adjust(obs, action, ctx)
            result["continuous_action"][8] = np.float32(.1 * self.calls)
            return result
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                              module_factories={"A": Stateful}, module_configs={"A": module_config(8)})
    first = composer.get_action(np.zeros(4))
    composer.get_action(np.zeros(4))
    composer.reset()
    restarted = composer.get_action(np.zeros(4))
    for key in first:
        np.testing.assert_array_equal(restarted[key], first[key])


def test_failure_requires_reset_before_retrying_a_partial_step():
    meta, spec, _ = building_case()
    bad = [True]
    class SometimesBad(Module):
        def adjust(self, obs, action, ctx):
            result = super().adjust(obs, action, ctx)
            result["continuous_action"][8] = 2 if bad[0] else .25
            return result
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                              module_factories={"A": SometimesBad}, module_configs={"A": module_config(8)})
    with pytest.raises(ContractError):
        composer.get_action(np.zeros(4))
    bad[0] = False
    with pytest.raises(ContractError, match="reset"):
        composer.get_action(np.zeros(4))
    composer.reset()
    assert composer.get_action(np.zeros(4))["continuous_action"][0] == np.float32(.125)


def test_B_can_start_equipment_and_preserves_C_continuous_setpoints():
    meta, spec, _ = building_case()
    class OffBase(Base):
        def get_action(self, obs):
            result = super().get_action(obs)
            result["discrete_action"][:] = 0
            return result
    composer = PolicyComposer(meta, spec, base_factory=OffBase, enable_b=True, enable_c=True,
                              module_factories={"B": Module, "C": Module},
                              module_configs={"B": module_config(0, "discrete_action", 1), "C": module_config(0, value=.5)})
    result = composer.get_action(np.zeros(4))
    assert result["discrete_action"][0] == 1
    assert result["continuous_action"][0] == np.float32(.5)
    np.testing.assert_array_equal(result["continuous_action"][1:], np.full(11, .125, dtype=np.float32))


def test_enabled_module_must_exist_and_expose_reset():
    meta, spec, _ = building_case()
    with pytest.raises(ContractError):
        PolicyComposer(meta, spec, base_factory=Base, enable_c=True)
    class NoReset(Module):
        reset = None
    with pytest.raises(ContractError):
        PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                       module_factories={"A": NoReset}, module_configs={"A": module_config(8)})


def test_disabled_modules_can_be_absent_from_the_package(tmp_path):
    root = Path(__file__).resolve().parents[1]
    package = tmp_path / "team" / "policy"
    package.mkdir(parents=True)
    (package.parent / "__init__.py").write_text("")
    for name in ["__init__.py", "action_validator.py", "composer.py"]:
        (package / name).write_bytes((root / "team/policy" / name).read_bytes())
    script = f"import sys; sys.path.insert(0, {str(root)!r}); sys.path.insert(0, {str(tmp_path)!r}); from team.policy.composer import PolicyComposer"
    subprocess.run([sys.executable, "-B", "-c", script], cwd=tmp_path, check=True, capture_output=True)


def test_existing_ZoneController_package_export_is_preserved():
    from team.policy import ZoneController
    from team.policy.zone_controller import ZoneController as Direct
    assert ZoneController is Direct


@pytest.mark.parametrize("a,b,c", [
    (False, False, False), (True, False, False),
    (False, True, False), (False, False, True),
    (True, True, False), (True, False, True),
    (False, True, True), (True, True, True),
])
def test_each_feature_flag_controls_only_its_module(a, b, c):
    meta, spec, _ = building_case()
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=a, enable_b=b, enable_c=c,
                              module_factories={"A": Module, "B": Module, "C": Module},
                              module_configs={"A": module_config(8), "B": module_config(0, "discrete_action", 0),
                                              "C": module_config(0, value=.5)})
    result = composer.get_action(np.zeros(4))
    assert result["continuous_action"][8] == np.float32(.25 if a else .125)
    assert result["continuous_action"][0] == np.float32(.5 if c else .125)
    assert result["discrete_action"][0] == (0 if b else 1)


@pytest.mark.parametrize("key", ["continuous_action", "discrete_action"])
def test_composer_rejects_module_output_aliasing_the_actual_input(key):
    meta, spec, _ = building_case()
    class Aliasing(Module):
        def adjust(self, obs, action, ctx):
            result = {name: value.copy() for name, value in action.items()}
            result[key] = action[key].view()
            return result
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                              module_factories={"A": Aliasing}, module_configs={"A": module_config(8)})
    with pytest.raises(ContractError, match="alias"):
        composer.get_action(np.zeros(4))


def test_composer_rejects_module_output_aliasing_observation():
    meta, spec, _ = building_case()
    class Aliasing(Module):
        def adjust(self, obs, action, ctx):
            return {"continuous_action": obs, "discrete_action": action["discrete_action"].copy()}
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                              module_factories={"A": Aliasing}, module_configs={"A": module_config(8)})
    with pytest.raises(ContractError, match="alias"):
        composer.get_action(np.full(12, .125, dtype=np.float32))


@pytest.mark.parametrize("target", ["action", "observation"])
def test_step_input_readonly_flag_cannot_be_reenabled(target):
    meta, spec, _ = building_case()
    class Unlocking(Module):
        def adjust(self, obs, action, ctx):
            value = obs if target == "observation" else action["continuous_action"]
            value.setflags(write=True)
            value[8 if target == "action" else 0] = .5
            return {key: array.copy() for key, array in action.items()}
    composer = PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                              module_factories={"A": Unlocking}, module_configs={"A": module_config(8)})
    with pytest.raises(ContractError):
        composer.get_action(np.zeros(4))


def test_metadata_array_readonly_flag_cannot_be_reenabled():
    meta, spec, _ = building_case()
    meta["floor_plan"] = np.zeros((2, 2))
    class Unlocking(Module):
        def __init__(self, metadata, config):
            metadata["floor_plan"].setflags(write=True)
            metadata["floor_plan"][0, 0] = 1
            super().__init__(metadata, config)
    with pytest.raises(ContractError):
        PolicyComposer(meta, spec, base_factory=Base, enable_a=True,
                       module_factories={"A": Unlocking}, module_configs={"A": module_config(8)})
    np.testing.assert_array_equal(meta["floor_plan"], np.zeros((2, 2)))


def test_context_cannot_be_injected_by_the_caller():
    meta, spec, _ = building_case()
    composer = PolicyComposer(meta, spec, base_factory=Base)
    with pytest.raises(TypeError):
        composer.get_action(np.zeros(4), ctx={"future_temperature": 300.0})


def test_base_is_called_once_per_step_and_kept_until_episode_reset():
    meta, spec, _ = building_case()
    created = []
    calls = []
    class CountingBase(Base):
        def __init__(self, metadata, action_spec):
            super().__init__(metadata, action_spec)
            created.append(self)
        def get_action(self, obs):
            calls.append(self)
            return super().get_action(obs)
    composer = PolicyComposer(meta, spec, base_factory=CountingBase)
    for _ in range(3):
        composer.get_action(np.zeros(4))
    assert len(created) == 1
    assert calls == [created[0], created[0], created[0]]
    composer.reset()
    composer.get_action(np.zeros(4))
    assert len(created) == 2
    assert calls[-1] is created[1]


def pid_replay_case(ahu_count, zone_count, shuffle):
    """Tao du lieu cam bien gia lap co du sai lech de PID cap nhat state."""
    meta, spec, _ = building_case(ahu_count, zone_count)
    meta["zone_action_indices"] = {
        f"VAV_{i + 1}": fields for i, fields in enumerate(meta["zone_action_indices"].values())
    }
    meta["ahu_zone_assignments"] = {
        f"ahu_{a + 1}": [f"room_{z + 1}" for z in range(zone_count) if z % ahu_count == a]
        for a in range(ahu_count)
    }
    names = ["hod_sin_000", "hod_cos_000", "dow_sin_000", "dow_cos_000"]
    for vav in meta["zone_action_indices"]:
        names.extend([f"{vav}_zone_air_temperature_sensor",
                      f"{vav}_zone_air_heating_temperature_setpoint_sensor",
                      f"{vav}_zone_air_cooling_temperature_setpoint_sensor"])
    meta.update(comfort_temp_window=(294., 298.), eco_temp_window=(289., 303.),
                morning_start_hour=8, evening_start_hour=18,
                observation_normalization_metadata={"zone_air_temperature_sensor": {"sample_mean": 295., "sample_std": 5.}})
    temperatures = [293.4, 293.4, 293.4, 296., 299., 299., 294., 293.7] * 4
    episodes = []
    for series in [temperatures, list(reversed(temperatures))]:
        rows = []
        for temperature in series:
            row = [0., -1., 0., 1.]
            for z in range(zone_count):
                row.extend([(temperature + .08 * (z % 2) - 295.) / 5., 294., 298.])
            rows.append(np.array(row, dtype=np.float64))
        episodes.append(rows)
    if shuffle:
        action_order = np.random.default_rng(11).permutation(meta["n_continuous_action"])
        for field in ["temp_indices", "pressure_indices", "recirculation_indices", "water_indices"]:
            meta[field] = [int(action_order[index]) for index in meta[field]]
        meta["zone_action_indices"] = {
            name: {field: int(action_order[index]) for field, index in reversed(list(fields.items()))}
            for name, fields in reversed(list(meta["zone_action_indices"].items()))
        }
        meta["ahu_zone_assignments"] = dict(reversed(list(meta["ahu_zone_assignments"].items())))
        obs_order = np.random.default_rng(19).permutation(len(names))
        names = [names[index] for index in obs_order]
        episodes = [[row[obs_order] for row in rows] for rows in episodes]
    meta["observation_field_names"] = names
    return meta, spec, episodes


@pytest.mark.parametrize("counts", [(1, 1), (2, 3)])
@pytest.mark.parametrize("shuffle", [False, True])
def test_real_pid_water_matches_two_full_observation_sequences_after_reset(counts, shuffle):
    """So sanh hai instance PID-water doc lap qua hai episode gia lap."""
    from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
    meta, spec, episodes = pid_replay_case(*counts, shuffle)
    composer = PolicyComposer(meta, spec)
    for episode_index, observations in enumerate(episodes):
        if episode_index:
            composer.reset()
        direct = PIDWaterResetPolicy(meta, spec)
        commands = []
        for observation in observations:
            original = observation.copy()
            expected = direct.get_action(observation)
            actual = composer.get_action(observation)
            for key in expected:
                assert actual[key].tobytes() == expected[key].tobytes()
            np.testing.assert_array_equal(observation, original)
            commands.append(float(actual["continuous_action"][meta["temp_indices"][0]]))
        if episode_index == 0:
            assert len(set(commands[:3])) > 1
