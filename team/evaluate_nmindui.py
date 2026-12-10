"""Register the R01/R04 experiment with the unmodified official evaluator."""

from __future__ import annotations

import atexit
import json
import os
from pathlib import Path

from numpy import generic

from smart_buildings import evaluate
from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy


DIAGNOSTICS_ENV = "NMINDUI_PRESSURE_DIAGNOSTICS"
HELPER = "team.evaluate_nmindui"
_instances = []


def _instrument(policy_class):
    class InstrumentedPolicy(policy_class):
        def __init__(self, building_meta_data, action_spec=None):
            super().__init__(building_meta_data, action_spec)
            _instances.append(self)

    return InstrumentedPolicy


POLICY_MAP = {
    policy.name: _instrument(policy)
    for policy in (Team3HeatBalancePolicy, Team3FlowPreservingPressurePolicy)
}


def _write_diagnostics(path: Path) -> None:
    episodes = []
    for policy in _instances:
        counters = dict(policy.experiment_diagnostics())
        # R01's guarded-step counter is created only on its first fallback.
        counters.setdefault("occupancy_guarded_steps", 0)
        episodes.append({
            "policy": policy.name,
            "action_steps": int(policy.k),
            "counters": {
                key: value.item() if isinstance(value, generic) else value
                for key, value in counters.items()
            },
        })
    payload = json.dumps({
        "schema_version": 1, "helper": HELPER, "instances": episodes,
    }, indent=2, allow_nan=False)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(payload + "\n")


def main() -> None:
    path = Path(os.environ[DIAGNOSTICS_ENV])
    _instances.clear()
    atexit.register(_write_diagnostics, path)
    official_policies = evaluate.POLICY_MAP
    evaluate.POLICY_MAP = POLICY_MAP
    try:
        evaluate.main()
    finally:
        evaluate.POLICY_MAP = official_policies


if __name__ == "__main__":
    main()
