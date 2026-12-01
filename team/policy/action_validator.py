"""Kiem tra action va quyen ghi lenh khi ghep cac module A/C/B"""
from collections.abc import Collection, Mapping
from copy import deepcopy

import numpy as np


class ContractError(ValueError):
    """Action hoac module vi pham quy uoc dieu khien chung cua nhom."""


class ActionValidator:
    """Kiem tra action va quyen ghi tung vi tri theo metadata da xac minh."""

    def __init__(self, metadata, action_spec, *, verified_pressure_indices=()):
        if not isinstance(action_spec, Mapping):
            raise ContractError("Action spec must be a mapping")
        self.spec = deepcopy(action_spec)
        expected = {"continuous_action": np.dtype("float32"), "discrete_action": np.dtype("int32")}
        if set(self.spec) != set(expected):
            raise ContractError("Expected continuous_action and discrete_action specs")
        for key, dtype in expected.items():
            spec = self.spec[key]
            if len(spec.shape) != 1 or np.dtype(spec.dtype) != dtype:
                raise ContractError(f"Invalid action spec for {key}")
        groups = self._validate_metadata(metadata)

        self._ownership = {owner: {key: set() for key in expected} for owner in ("A", "B", "C")}
        self._claims = {key: set() for key in expected}
        for field in ("temp_indices", "recirculation_indices", "water_indices"):
            self._claim("C", "continuous_action", groups[field])
        for fields in metadata["zone_action_indices"].values():
            for field in ("supply_air_damper_percentage_command", "reheat_valve_percentage_command"):
                if field in fields:
                    self._claim("A", "continuous_action", [fields[field]])

        pressure = groups["pressure_indices"]
        if pressure & self._claims["continuous_action"]:
            raise ContractError("Pressure metadata collides with another actuator group")
        verified_pressure = self._indices(verified_pressure_indices, "continuous_action")
        if not verified_pressure <= pressure:
            raise ContractError("Verified pressure slots must belong to pressure_indices")
        self._claim("C", "continuous_action", verified_pressure)

        ahu_count = len(metadata["ahu_zone_assignments"])
        if self.spec["discrete_action"].shape[0] != ahu_count + 1:
            raise ContractError("Cannot identify AHU/pump discrete slots from metadata")
        self._claim("B", "discrete_action", range(ahu_count + 1))

    def _validate_metadata(self, metadata):
        """Kiem tra cac truong bat buoc va tinh nhat quan cua mapping actuator."""
        required = {
            "n_continuous_action", "n_discrete_action", "temp_indices", "pressure_indices",
            "recirculation_indices", "water_indices", "zone_action_indices", "ahu_zone_assignments",
        }
        if not isinstance(metadata, Mapping):
            raise ContractError("Metadata must be a mapping")
        missing = required - set(metadata)
        if missing:
            raise ContractError("Missing metadata fields: " + ", ".join(sorted(missing)))
        for key, meta_key in [("continuous_action", "n_continuous_action"),
                              ("discrete_action", "n_discrete_action")]:
            value = metadata[meta_key]
            if (isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer))
                    or value != self.spec[key].shape[0]):
                raise ContractError(f"Invalid metadata size: {meta_key}")
        for field in ("zone_action_indices", "ahu_zone_assignments"):
            if not isinstance(metadata[field], Mapping):
                raise ContractError(f"{field} must be a mapping")

        groups = {}
        all_indices = []
        for field in ("temp_indices", "recirculation_indices", "water_indices", "pressure_indices"):
            try:
                groups[field] = self._indices(metadata[field], "continuous_action")
            except ContractError as error:
                raise ContractError(f"{field}: {error}") from error
            all_indices.extend(groups[field])
        ahu_count = len(metadata["ahu_zone_assignments"])
        for field in ("temp_indices", "recirculation_indices"):
            if len(groups[field]) != ahu_count:
                raise ContractError(f"{field} must match the AHU count")
        if len(groups["water_indices"]) != 1:
            raise ContractError("water_indices must identify the single HWS temperature")
        if len(groups["pressure_indices"]) < ahu_count + 1:
            raise ContractError("pressure_indices is missing AHU/HWS pressure slots")
        for device, fields in metadata["zone_action_indices"].items():
            if not isinstance(fields, Mapping):
                raise ContractError(f"zone_action_indices[{device!r}] must be a mapping")
            all_indices.extend(self._indices(tuple(fields.values()), "continuous_action"))
        covered = self._indices(all_indices, "continuous_action")
        if len(covered) != self.spec["continuous_action"].shape[0]:
            raise ContractError("Metadata leaves continuous_action slots unidentified")
        return groups

    def _indices(self, values, key):
        if (not isinstance(values, Collection) or isinstance(values, (str, bytes, Mapping))
                or isinstance(values, np.ndarray) and values.ndim != 1):
            raise ContractError(f"{key} slots must be a one-dimensional collection")
        result = set()
        for value in values:
            if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
                raise ContractError(f"Non-integer {key} slot: {value!r}")
            index = int(value)
            if not 0 <= index < self.spec[key].shape[0] or index in result:
                raise ContractError(f"Invalid or duplicate {key} slot: {index}")
            result.add(index)
        return result

    def _claim(self, owner, key, indices):
        slots = self._indices(indices, key)
        if slots & self._claims[key]:
            raise ContractError(f"Actuator ownership collision in {key}")
        self._claims[key].update(slots)
        self._ownership[owner][key].update(slots)

    def slots_for(self, owner):
        """Tra ve cac vi tri duoc phep ghi, bao ve du lieu quyen ghi ben trong."""
        if owner not in self._ownership:
            raise ContractError(f"Unknown module owner: {owner}")
        return {key: frozenset(slots) for key, slots in self._ownership[owner].items()}

    def validate(self, action):
        """Kiem tra action va tra ve cac mang sao chep doc lap, giu dung gia tri."""
        if not isinstance(action, Mapping) or set(action) != set(self.spec):
            raise ContractError("Action keys must exactly match the action spec")
        result = {}
        for key, spec in self.spec.items():
            value = action[key]
            if not isinstance(value, np.ndarray):
                raise ContractError(f"{key} must be a NumPy array")
            if value.shape != tuple(spec.shape) or value.dtype != np.dtype(spec.dtype):
                raise ContractError(f"Invalid shape or dtype for {key}")
            if not np.isfinite(value).all():
                raise ContractError(f"Nonfinite value in {key}")
            if np.any(value < spec.low) or np.any(value > spec.high):
                raise ContractError(f"Value outside action spec in {key}")
            if key == "continuous_action" and (np.any(value < -1) or np.any(value > 1)):
                raise ContractError("Continuous action outside [-1, 1]")
            if key == "discrete_action" and not np.isin(value, [0, 1]).all():
                raise ContractError("Discrete actions must be binary")
            result[key] = value.copy()
        return result

    def validate_declarations(self, owner, declared_slots):
        """Kiem tra cac vi tri module khai bao co thuoc quyen cua thanh vien do."""
        allowed = self.slots_for(owner)
        if not isinstance(declared_slots, Mapping) or set(declared_slots) != set(self.spec):
            raise ContractError(f"{owner} must declare both action groups")
        for key in self.spec:
            if not self._indices(declared_slots[key], key) <= allowed[key]:
                raise ContractError(f"{owner} declared a slot outside its ownership")

    def validate_update(self, owner, before, after, declared_slots, *, input_arrays=None):
        """Kiem tra ca quyen khai bao va nhung vi tri module thuc su thay doi."""
        self.validate_declarations(owner, declared_slots)
        previous = self.validate(before)
        result = self.validate(after)
        shared_inputs = list(before.values()) if input_arrays is None else list(input_arrays)
        for key in self.spec:
            if any(np.shares_memory(after[key], value) for value in shared_inputs):
                raise ContractError(f"{owner} output aliases input/output storage in {key}")
            shared_inputs.append(after[key])
            changed = set(np.flatnonzero(result[key] != previous[key]).tolist())
            if not changed <= set(declared_slots[key]):
                raise ContractError(f"{owner} changed an undeclared {key} slot")
        return result
