"""DEV-only extension of the pinned B08 ComposerV3 research policy.

A's zone code is loaded from its reviewed Git blobs. B and C proposals
are independently selectable. The defaults reproduce original ComposerV3.
"""

from functools import lru_cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import numpy as np

from team_tools.audit_a_contract import A_SHA
from team_tools.build_kaggle_trial import policy_sources
from team_tools.dataset import digest


COMPOSER = (Path(__file__).resolve().parents[1] / "artifacts"
            / "b07-composer-v3-20261129-01" / "composer_v3_policy.py")
COMPOSER_SHA256 = "bf2ba2d14ac70dd6295f53c2fa6f6cd018fafbcde038508e6fea98ca8cf1057d"


@lru_cache(maxsize=1)
def composer_source():
    if digest(COMPOSER) != COMPOSER_SHA256:
        raise ValueError("ComposerV3 source does not match B08")
    spec = spec_from_file_location("composer_v3_policy", COMPOSER)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@lru_cache(maxsize=1)
def latest_zone_controller():
    sources, provenance = policy_sources("candidate_a", A_SHA)
    for source, record in zip(sources, provenance, strict=True):
        if record["path"] == "team/policy/zone_controller.py":
            namespace = {"__name__": "pinned_a_zone"}
            exec(compile(source, record["path"], "exec"), namespace)
            return namespace["ZoneController"]
    raise ValueError("Missing pinned A zone controller")


class TeamHVACResearchPolicy(composer_source().ComposerV3Policy):
    """Guarded changes for occupied, cold zones and owner-specific ablations."""

    def __init__(self, meta, spec, *, latest_a=False, persistent_cold_b=False,
                 heat_pressure_c=False, **kwargs):
        super().__init__(meta, spec, **kwargs)
        self.persistent_cold_b = persistent_cold_b
        self.heat_pressure_c = heat_pressure_c
        self._cold_previous = {}
        self._persistent = {}
        self.interventions = {"B": 0, "C": 0}
        if latest_a:
            self.zone_controller = latest_zone_controller()(meta, enabled=self.enable_zone_a)

    def reset(self):
        super().reset()
        if hasattr(self, "_cold_previous"):
            self._cold_previous.clear()
            self._persistent.clear()
            self.interventions = dict.fromkeys(self.interventions, 0)

    def _ahu_error(self, obs, ctrl, low, high):
        error = super()._ahu_error(obs, ctrl, low, high)
        if not (self.persistent_cold_b or self.heat_pressure_c):
            return error
        run_idx = ctrl["run_discrete_idx"]
        outdoor_idx = ctrl.get("oat_idx")
        if (not self._is_comfort_now(obs) or outdoor_idx is None
                or not np.isfinite(obs[outdoor_idx]) or obs[outdoor_idx] >= low):
            self._cold_previous.pop(run_idx, None)
            return error
        cold = set()
        competing_cooling = False
        for vav, idx, actions in ctrl["zones"]:
            raw = obs[idx]
            if not np.isfinite(raw):
                self._cold_previous.pop(run_idx, None)
                return error
            lo, hi = self._zone_band(obs, vav, low, high)
            temp = self._denormalize_zone_temp(raw)
            reheat_idx = actions.get("reheat_valve_percentage_command")
            if lo - temp >= 4.0 and reheat_idx is not None:
                cold.add(reheat_idx)
            competing_cooling |= temp - hi >= 1.0
        if competing_cooling:
            cold.clear()
        persistent = cold & self._cold_previous.get(run_idx, set())
        self._cold_previous[run_idx] = cold
        if persistent:
            self._persistent[run_idx] = persistent
            if self.persistent_cold_b and error == 0.0:
                self.interventions["B"] += 1
                return 0.40
        return error

    def get_action(self, obs):
        self._persistent.clear()
        action = super().get_action(obs)
        if self._persistent:
            self._apply_pressure_relief(action)
        else:
            # Invalid time features short-circuit the parent before _ahu_error.
            indices = [self.hod_sin_index, self.hod_cos_index,
                       self.dow_sin_index, self.dow_cos_index]
            if not np.isfinite(obs[indices]).all():
                self._cold_previous.clear()
        return action

    def _apply_pressure_relief(self, action):
        if not (self.heat_pressure_c and self.enable_trim_respond_c):
            return
        disc, cont = action["discrete_action"], action["continuous_action"]
        if (not 0 <= self.water_discrete_idx < len(disc)
                or not disc[self.water_discrete_idx]
                or self.water_pressure_idx is None or cont[self.water_pressure_idx] <= -1.0):
            return
        for ctrl in self.ahu_controllers:
            run_idx, pressure_idx = ctrl["run_discrete_idx"], ctrl["pressure_idx"]
            if run_idx not in self._persistent or not disc[run_idx] or pressure_idx is None:
                continue
            heat_effort = cont[ctrl["temp_idx"]]
            if heat_effort <= 0.0 or not any(
                cont[i] >= 0.0 for i in self._persistent[run_idx]
            ):
                continue
            # Permit up to 240 Pa extra, bounded by the untrimmed PID request.
            pressure = cont[pressure_idx]
            ceiling = self._commanded_pressure(float(heat_effort))
            amended = min(pressure + 0.24, ceiling)
            if amended > pressure:
                cont[pressure_idx] = amended
                self.interventions["C"] += 1
