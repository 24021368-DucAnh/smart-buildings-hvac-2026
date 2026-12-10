"""Register the R04/R09 policies with the official evaluator."""

from __future__ import annotations

import os
from pathlib import Path

from team import evaluate_nmindui as diagnostics
from team.research.nmindui_20261209.empty_confirm import Team3AdaptiveEmptyConfirmPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy


HELPER = "team.evaluate_nmindui_r09"
POLICY_MAP = {
    policy.name: diagnostics._instrument(policy)
    for policy in (Team3FlowPreservingPressurePolicy, Team3AdaptiveEmptyConfirmPolicy)
}


def _write_diagnostics(path: Path) -> None:
    # Scope the helper name to this diagnostics write before B02 hashes summary.json.
    previous = diagnostics.HELPER
    diagnostics.HELPER = HELPER
    try:
        diagnostics._write_diagnostics(path)
    finally:
        diagnostics.HELPER = previous


def main() -> None:
    path = Path(os.environ[diagnostics.DIAGNOSTICS_ENV])
    if path.exists() or (path.parent / "results").exists():
        raise FileExistsError("experimental evaluator requires a new results directory")
    diagnostics._instances.clear()
    official_policies = diagnostics.evaluate.POLICY_MAP
    diagnostics.evaluate.POLICY_MAP = POLICY_MAP
    try:
        diagnostics.evaluate.main()
        _write_diagnostics(path)
    finally:
        diagnostics.evaluate.POLICY_MAP = official_policies


if __name__ == "__main__":
    main()
