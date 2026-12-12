"""Register the R04/R20/R26C/R28C/R30 policies with the official evaluator."""

from __future__ import annotations

import atexit
import os
from pathlib import Path

from team import evaluate_nmindui as diagnostics
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy
from team.research.nmindui_20261209.service_cycle import Team3ServiceCyclePolicy
from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy


HELPER = "team.evaluate_nmindui_r30"
POLICY_MAP = {
    policy.name: diagnostics._instrument(policy)
    for policy in (Team3FlowPreservingPressurePolicy, Team3EarnedMarginPolicy,
                   Team3RecoveryPolicy, Team3ServiceCyclePolicy, Team3HeatedReleasePolicy)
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
