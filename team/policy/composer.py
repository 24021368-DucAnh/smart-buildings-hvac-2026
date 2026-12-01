"""Ghep Base -> A -> C -> B va kiem tra quy uoc cua tung module."""
from collections.abc import Mapping
from copy import deepcopy
from types import MappingProxyType

import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from team.policy.action_validator import ActionValidator, ContractError


def _read_only(value):
    """Sao chep du lieu va chuyen cac mang, container long nhau sang chi doc."""
    if isinstance(value, np.ndarray):
        result = value.copy()
        result.setflags(write=False)
        return result.view()
    if isinstance(value, Mapping):
        return MappingProxyType({key: _read_only(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_read_only(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(value)
    return deepcopy(value)


class PolicyComposer:
    """Ghep cac module duoc bat va bao loi ro khi co vi pham quy uoc.

    verified_pressure_indices la cac vi tri ap suat da duoc doi chieu.
    Khi mot buoc loi, can reset truoc khi thu lai vi bo dieu khien co the
    da cap nhat state. Reset tao lai Base va module cho episode moi.
    """

    name = "composed"

    def __init__(self, building_meta_data, action_spec, *, enable_a=False,
                 enable_b=False, enable_c=False, module_factories=None,
                 module_configs=None, verified_pressure_indices=(),
                 base_factory=PIDWaterResetPolicy):
        self._metadata = deepcopy(building_meta_data)
        self._spec = deepcopy(action_spec)
        self._validator = ActionValidator(self._metadata, self._spec,
                                          verified_pressure_indices=verified_pressure_indices)
        self._enabled = {"A": enable_a, "C": enable_c, "B": enable_b}
        if not all(isinstance(value, (bool, np.bool_)) for value in self._enabled.values()):
            raise ContractError("Feature flags must be booleans")
        self._factories = dict(module_factories or {})
        self._configs = deepcopy(module_configs or {})
        if (set(self._factories) | set(self._configs)) - set(self._enabled):
            raise ContractError("Module factories/configs must use A, B, C owner names")
        self._base_factory = base_factory
        self.reset()

    def reset(self):
        """Tao state dieu khien doc lap cho mot episode moi."""
        self._failed = True
        self._modules = {}
        try:
            self._base = self._base_factory(_read_only(self._metadata), deepcopy(self._spec))
            for owner, enabled in self._enabled.items():
                if not enabled:
                    continue
                factory = self._factories.get(owner)
                if not callable(factory):
                    raise ContractError(f"Enabled module {owner} has no factory")
                module = factory(_read_only(self._metadata), _read_only(self._configs.get(owner, {})))
                if not callable(getattr(module, "adjust", None)) or not callable(getattr(module, "reset", None)):
                    raise ContractError(f"Module {owner} must provide adjust and reset")
                module.reset()
                declarations = getattr(module, "action_slots", None)
                self._validator.validate_declarations(owner, declarations)
                slots = {key: frozenset(values) for key, values in declarations.items()}
                self._modules[owner] = (module, slots)
        except Exception as error:
            raise ContractError(f"Controller initialization/reset failed: {error}") from error
        self._failed = False

    def get_action(self, obs):
        """Tra ve action hop le, bao ve dau vao va quyen ghi cua tung thanh vien."""
        if self._failed:
            raise ContractError("A previous step failed; call reset before retrying")
        stage = "Base"
        try:
            context = {f"enable_{owner.lower()}": bool(value)
                       for owner, value in self._enabled.items()}
            action = self._validator.validate(self._base.get_action(_read_only(obs)))
            for owner, (module, slots) in self._modules.items():
                stage = owner
                previous = action
                module_obs = _read_only(obs)
                module_action = _read_only(action)
                adjusted = module.adjust(module_obs, module_action, _read_only(context))
                action = self._validator.validate_update(
                    owner, previous, adjusted, slots,
                    input_arrays=(module_obs, *module_action.values()),
                )
        except Exception as error:
            self._failed = True
            raise ContractError(f"{stage} action failed: {error}") from error
        return action
