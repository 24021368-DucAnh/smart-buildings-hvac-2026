"""Register the R01/R04 experiment with the unmodified official evaluator."""

from __future__ import annotations

import atexit
import hashlib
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
    payload = (json.dumps({
        "schema_version": 1, "helper": HELPER, "instances": episodes,
    }, indent=2, allow_nan=False) + "\n").encode("utf-8")
    with path.open("xb") as stream:
        stream.write(payload)

    summaries = list((path.parent / "results").glob("*/*/*/summary.json"))
    if len(summaries) != 1 or len(episodes) != 1:
        return
    summary_path = summaries[0]
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if summary["policy"] != episodes[0]["policy"] or "diagnostic_sha256" in summary:
        raise ValueError("unexpected experimental summary for diagnostics binding")
    # B02 hashes the producer summary after this hook has finished.
    summary["diagnostic_sha256"] = hashlib.sha256(payload).hexdigest()
    temporary = summary_path.with_suffix(".json.nmindui-tmp")
    with temporary.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    temporary.replace(summary_path)


def main() -> None:
    path = Path(os.environ[DIAGNOSTICS_ENV])
    if path.exists() or (path.parent / "results").exists():
        raise FileExistsError("experimental evaluator requires a new results directory")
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
