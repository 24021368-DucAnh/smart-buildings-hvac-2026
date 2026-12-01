"""Kiem tra quy uoc action qua giao dien Validator. Co su ho tro cua AI."""
from copy import deepcopy
from types import SimpleNamespace

import numpy as np
import pytest

from team.policy.action_validator import ActionValidator, ContractError


def building_case(ahu_count=2, zone_count=2):
    plant_size = 3 * ahu_count + 2
    continuous_size = plant_size + 2 * zone_count
    meta = {
        "n_continuous_action": continuous_size,
        "n_discrete_action": ahu_count + 1,
        "temp_indices": list(range(0, 3 * ahu_count, 3)),
        "pressure_indices": list(range(1, 3 * ahu_count, 3)) + [3 * ahu_count + 1],
        "recirculation_indices": list(range(2, 3 * ahu_count, 3)),
        "water_indices": [3 * ahu_count],
        "ahu_zone_assignments": {f"unit_{i}": [] for i in range(ahu_count)},
        "zone_action_indices": {
            f"zone_{i}": {
                "supply_air_damper_percentage_command": plant_size + 2 * i,
                "reheat_valve_percentage_command": plant_size + 2 * i + 1,
            }
            for i in range(zone_count)
        },
    }
    spec = {
        "continuous_action": SimpleNamespace(shape=(continuous_size,), dtype=np.dtype("float32"), low=-1., high=1.),
        "discrete_action": SimpleNamespace(shape=(ahu_count + 1,), dtype=np.dtype("int32"), low=0, high=1),
    }
    action = {
        "continuous_action": np.zeros(continuous_size, dtype=np.float32),
        "discrete_action": np.zeros(ahu_count + 1, dtype=np.int32),
    }
    return meta, spec, action


def test_valid_action_is_preserved_with_independent_arrays():
    meta, spec, action = building_case()
    result = ActionValidator(meta, spec).validate(action)
    for key in action:
        np.testing.assert_array_equal(result[key], action[key])
        assert not np.shares_memory(result[key], action[key])


@pytest.mark.parametrize("key,value", [
    ("continuous_action", np.zeros(12, dtype=np.float64)),
    ("continuous_action", np.zeros(11, dtype=np.float32)),
    ("continuous_action", np.full(12, np.nan, dtype=np.float32)),
    ("continuous_action", np.full(12, np.inf, dtype=np.float32)),
    ("continuous_action", np.full(12, 1.01, dtype=np.float32)),
    ("discrete_action", np.zeros(3, dtype=np.float32)),
    ("discrete_action", np.full(3, 2, dtype=np.int32)),
])
def test_invalid_action_is_rejected_before_any_cast(key, value):
    meta, spec, action = building_case()
    action[key] = value
    with pytest.raises(ContractError):
        ActionValidator(meta, spec).validate(action)


def test_actual_action_spec_bounds_and_extra_keys_are_checked():
    meta, spec, action = building_case()
    spec["continuous_action"].low = -.5
    action["continuous_action"][0] = -.75
    with pytest.raises(ContractError):
        ActionValidator(meta, spec).validate(action)
    action["continuous_action"][0] = 0
    action["unexpected"] = np.zeros(1)
    with pytest.raises(ContractError):
        ActionValidator(meta, spec).validate(action)


@pytest.mark.parametrize("counts,expected_zone", [((1, 1), {5, 6}), ((2, 2), {8, 9, 10, 11})])
def test_ownership_uses_runtime_metadata(counts, expected_zone):
    meta, spec, _ = building_case(*counts)
    validator = ActionValidator(meta, spec)
    assert validator.slots_for("A")["continuous_action"] == expected_zone
    assert validator.slots_for("B")["discrete_action"] == set(range(counts[0] + 1))


def test_pressure_group_is_not_automatically_granted_to_C():
    meta, spec, before = building_case()
    after = deepcopy(before)
    after["continuous_action"][1] = .5
    declared = {"continuous_action": {1}, "discrete_action": set()}
    with pytest.raises(ContractError):
        ActionValidator(meta, spec).validate_update("C", before, after, declared)
    ActionValidator(meta, spec, verified_pressure_indices=[1]).validate_update("C", before, after, declared)


def test_unknown_pressure_like_slot_stays_protected():
    meta, spec, _ = building_case()
    meta["pressure_indices"].append(12)
    meta["n_continuous_action"] = 13
    spec["continuous_action"].shape = (13,)
    validator = ActionValidator(meta, spec)
    assert 12 not in validator.slots_for("C")["continuous_action"]


@pytest.mark.parametrize("bad_index", [-1, 12, 1.0, True])
def test_metadata_indices_must_be_valid_integer_slots(bad_index):
    meta, spec, _ = building_case()
    meta["temp_indices"] = [bad_index]
    with pytest.raises(ContractError):
        ActionValidator(meta, spec)


def test_collision_between_zone_and_plant_is_rejected():
    meta, spec, _ = building_case()
    meta["zone_action_indices"]["zone_0"]["supply_air_damper_percentage_command"] = 0
    with pytest.raises(ContractError):
        ActionValidator(meta, spec)


def test_actual_changes_must_be_declared_and_owned():
    meta, spec, before = building_case()
    validator = ActionValidator(meta, spec)
    after = deepcopy(before)
    after["continuous_action"][8] = .25
    with pytest.raises(ContractError):
        validator.validate_update("C", before, after, validator.slots_for("C"))
    with pytest.raises(ContractError):
        validator.validate_update("A", before, after, {"continuous_action": {9}, "discrete_action": set()})
    validator.validate_update("A", before, after, validator.slots_for("A"))


@pytest.mark.parametrize("field", [
    "n_continuous_action", "n_discrete_action", "temp_indices", "pressure_indices",
    "recirculation_indices", "water_indices", "zone_action_indices", "ahu_zone_assignments",
])
def test_missing_metadata_reports_a_contract_error(field):
    meta, spec, _ = building_case()
    del meta[field]
    with pytest.raises(ContractError, match=field):
        ActionValidator(meta, spec)


@pytest.mark.parametrize("field,value", [
    ("n_continuous_action", 12.0),
    ("n_discrete_action", 3.0),
    ("zone_action_indices", []),
    ("ahu_zone_assignments", None),
    ("temp_indices", [0]),
    ("recirculation_indices", []),
    ("water_indices", []),
    ("pressure_indices", [1, 4]),
])
def test_inconsistent_metadata_reports_a_contract_error(field, value):
    meta, spec, _ = building_case()
    meta[field] = value
    with pytest.raises(ContractError, match=field):
        ActionValidator(meta, spec)


@pytest.mark.parametrize("field", ["continuous_action", "discrete_action"])
def test_missing_action_keys_are_rejected(field):
    meta, spec, action = building_case()
    del action[field]
    with pytest.raises(ContractError):
        ActionValidator(meta, spec).validate(action)


@pytest.mark.parametrize("key", ["continuous_action", "discrete_action"])
def test_module_output_must_not_alias_its_input(key):
    meta, spec, before = building_case()
    after = deepcopy(before)
    after[key] = before[key].view()
    validator = ActionValidator(meta, spec)
    with pytest.raises(ContractError, match="alias"):
        validator.validate_update("A", before, after, validator.slots_for("A"))


def test_module_output_groups_must_have_independent_storage():
    meta, spec, before = building_case()
    buffer = np.zeros(12, dtype=np.float32)
    after = {"continuous_action": buffer, "discrete_action": buffer[:3].view(np.int32)}
    validator = ActionValidator(meta, spec)
    with pytest.raises(ContractError, match="alias"):
        validator.validate_update("A", before, after, validator.slots_for("A"))


@pytest.mark.parametrize("counts", [(1, 1), (2, 3)])
def test_shuffled_action_mapping_keeps_ownership_on_the_same_actuators(counts):
    meta, spec, _ = building_case(*counts)
    size = meta["n_continuous_action"]
    permutation = np.random.default_rng(7).permutation(size)
    expected_a = {int(permutation[index]) for fields in meta["zone_action_indices"].values() for index in fields.values()}
    expected_c = {int(permutation[index]) for field in ["temp_indices", "recirculation_indices", "water_indices"] for index in meta[field]}
    for field in ["temp_indices", "pressure_indices", "recirculation_indices", "water_indices"]:
        meta[field] = [int(permutation[index]) for index in meta[field]]
    meta["zone_action_indices"] = {
        name: {field: int(permutation[index]) for field, index in reversed(list(fields.items()))}
        for name, fields in reversed(list(meta["zone_action_indices"].items()))
    }
    meta["ahu_zone_assignments"] = dict(reversed(list(meta["ahu_zone_assignments"].items())))
    validator = ActionValidator(meta, spec)
    assert validator.slots_for("A")["continuous_action"] == expected_a
    assert validator.slots_for("C")["continuous_action"] == expected_c
    assert not validator.slots_for("A")["continuous_action"] & validator.slots_for("C")["continuous_action"]


@pytest.mark.parametrize("owner,declared", [
    ("A", {"continuous_action": [0], "discrete_action": []}),
    ("C", {"continuous_action": [], "discrete_action": [0]}),
    ("B", {"continuous_action": [0], "discrete_action": []}),
    ("A", {"continuous_action": [8, 8], "discrete_action": []}),
])
def test_wrong_action_group_and_duplicate_declarations_are_rejected(owner, declared):
    meta, spec, _ = building_case()
    with pytest.raises(ContractError):
        ActionValidator(meta, spec).validate_declarations(owner, declared)
