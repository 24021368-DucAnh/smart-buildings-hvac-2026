"""Register startup research policies with the official evaluator."""

from __future__ import annotations

import atexit
import os
from pathlib import Path

import numpy as np

from team import evaluate_nmindui as diagnostics
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.deadline_start import Team3DeadlineStartPolicy
from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy
from team.research.nmindui_20261209.service_cycle import Team3ServiceCyclePolicy

HELPER = "team.evaluate_nmindui_r24"
POLICY_MAP = {
    policy.name: diagnostics._instrument(policy)
    for policy in (Team3FlowPreservingPressurePolicy, Team3DeadlineStartPolicy,
                   Team3EarnedMarginPolicy, Team3RecoveryPolicy)
}


class _CycleTrace(diagnostics._instrument(Team3ServiceCyclePolicy)):
    """Local event study. Only observed counts, estimator outputs and issued decisions."""

    def reset(self):
        super().reset()
        self.events = []

    def get_action(self, obs):
        action = super().get_action(obs)
        shock = (self.innovation / self.sensitivity if self.innovation is not None
                 else np.full(self.nz, np.nan))
        self.events.append((self.count_1, shock, self.departures.copy(), self.released.copy()))
        return action


POLICY_MAP[Team3ServiceCyclePolicy.name] = _CycleTrace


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
        for instance in diagnostics._instances:
            if isinstance(instance, _CycleTrace) and instance.events:
                count, shock, departures, released = zip(*instance.events)
                with path.with_name("events.npz").open("xb") as stream:
                    np.savez_compressed(stream, count=np.asarray(count, float), shock=shock,
                                        departures=departures, released=released,
                                        ahu=instance.zone_ahu, area=instance.area)
    finally:
        diagnostics.evaluate.POLICY_MAP = official_policies


if __name__ == "__main__":
    main()
