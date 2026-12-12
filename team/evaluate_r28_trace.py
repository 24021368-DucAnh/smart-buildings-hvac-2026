"""Register the R20/R27 policies with the official evaluator."""

from __future__ import annotations

import atexit
import hashlib
import numpy as np
import os
from pathlib import Path

from team import evaluate_nmindui as diagnostics
from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy
from team.research.nmindui_20261209.closing_step import Team3ClosingStepPolicy


HELPER = "team.evaluate_r28_trace"


def traced(parent):
    """Observe post-decision state. No inputs beyond the policy observation."""
    class Trace(parent):
        def __init__(self, *args, **kwargs):
            self.reference = parent(*args, **kwargs)
            super().__init__(*args, **kwargs)

        def reset(self):
            self.reference.reset()
            super().reset()
            self.frames = []
            self.mismatch = 0

        def get_action(self, obs):
            ref = self.reference.get_action(obs)
            result = super().get_action(obs)
            self.mismatch += int(any(not np.array_equal(result[k], ref[k])
                                     for k in ("discrete_action", "continuous_action")))
            estimate, low, high, seen = self.debug
            conductance, supply, heat, now, _ = self.applied[-1]
            arr = np.asarray(obs).reshape(-1)
            self.frames.append(dict(
                seen=seen.copy(), estimate=estimate.copy(), low=low.copy(), high=high.copy(),
                released=self.released.copy(), departures=self.departures.copy(),
                heat=heat.copy(), supply=supply.copy(), conductance=conductance.copy(),
                capacity=self._capacity(), count=arr[self.count_col],
                hour=self._clock(arr)[0], now=now, lead=self.lead_scale,
                noise=self.noise.copy(), load=self.load.copy(), mass=self.mass.copy(),
                gain=self.gain.copy(), peak=self.peak,
                signature=np.median(self.samples) if self.samples else np.nan,
                innovation=self.innovation.copy() if self.innovation is not None else np.full(self.nz, np.nan),
                sensitivity=self.sensitivity.copy() if self.sensitivity is not None else np.full(self.nz, np.nan),
                action=result["discrete_action"].copy(),
                wire=result["continuous_action"].copy()))
            return result

        def dump(self, path):
            if self.mismatch or self.reference.stats.get("guarded_steps", 0) or len(self.frames) != self.k:
                raise ValueError("action divergence or incomplete trace")
            with path.open("xb") as f:
                np.savez(f, zones=np.asarray(self.zones), zone_ahu=self.zone_ahu,
                         person_w=self.PERSON_W, **{k: np.stack([r[k] for r in self.frames])
                                                    for k in self.frames[0]})
            self.pin = hashlib.sha256(path.read_bytes()).hexdigest()

        def experiment_diagnostics(self):
            # Encode SHA as small integer words in the producer-bound numeric counters.
            return {**super().experiment_diagnostics(), "trace_steps": len(self.frames),
                    "trace_action_mismatch": self.mismatch,
                    **{f"trace_pin_{i}": int(self.pin[i:i+8], 16) for i in range(0, 64, 8)}}

    return Trace


POLICY_MAP = {
    policy.name: diagnostics._instrument(traced(policy))
    for policy in (Team3EarnedMarginPolicy, Team3ClosingStepPolicy)
}


def _write_diagnostics(path: Path) -> None:
    # The existing producer hook binds the diagnostics to summary.json before
    # B02 hashes the summary. Scope the helper name to that hook alone.
    previous = diagnostics.HELPER
    diagnostics.HELPER = HELPER
    try:
        policy, = diagnostics._instances
        policy.dump(path.with_name("trace.npz"))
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
