"""Register the R30/R31/R32/R32T policies with the official evaluator."""

from __future__ import annotations

import atexit
import os
from pathlib import Path

from team import evaluate_nmindui as diagnostics
from team.research.nmindui_20261209.directional_reserve import Team3DirectionalReservePolicy
from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy


from team.research.nmindui_20261209.reserve_ablation import Team3RelaxOnlyPolicy, Team3TightenOnlyPolicy

HELPER = "team.evaluate_nmindui_r32"
POLICY_MAP = {
    policy.name: diagnostics._instrument(policy)
    for policy in (Team3HeatedReleasePolicy, Team3DirectionalReservePolicy,
                   Team3RelaxOnlyPolicy, Team3TightenOnlyPolicy)
}


def _write_diagnostics(path: Path) -> None:
    # The existing producer hook binds the diagnostics to summary.json before
    # B02 hashes the summary. Scope the helper name to that hook alone.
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
    atexit.register(_write_diagnostics, path)
    official_policies = diagnostics.evaluate.POLICY_MAP
    diagnostics.evaluate.POLICY_MAP = POLICY_MAP
    try:
        diagnostics.evaluate.main()
    finally:
        diagnostics.evaluate.POLICY_MAP = official_policies


if __name__ == "__main__":
    main()
