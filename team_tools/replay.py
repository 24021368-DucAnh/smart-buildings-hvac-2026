"""Replay one controller arm on a shipped scenario and verify against published evidence."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path

for _env_key in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMBA_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
):
    os.environ.setdefault(_env_key, "1")
os.environ.setdefault("MPLBACKEND", "Agg")

from team.hvac import (
    AdaptiveDispatchPolicy,
    HeatedReleasePolicy,
    HourlyHeatPolicy,
    ThermalMPCPolicy,
    ThermalPhysicsPolicy,
    TrustDecisionPolicy,
)

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS_DIR = ROOT / "smart_buildings" / "training_scenarios"
DEV_SMALL = (
    "building_train_1/fairbanks_1",
    "building_train_2/denver_8",
    "building_train_4/phoenix_8",
    "building_train_5/atlanta_6",
    "building_train_7/singapore_6",
)
EXTRA_TRAIN8 = ("building_train_8/fairbanks_8", "building_train_8/denver_6")
ALL_CASES = DEV_SMALL + EXTRA_TRAIN8
SMOKE_STEPS, FULL_STEPS = 288, 8640

POLICIES = {
    "R38": (HourlyHeatPolicy, {}),
    "HOLD": (HourlyHeatPolicy, {"method": "hold"}),
    "M46": (AdaptiveDispatchPolicy, {"closing_enabled": False}),
    "M50": (HeatedReleasePolicy, {}),
    "PHYS": (ThermalPhysicsPolicy, {}),
    "R41": (ThermalMPCPolicy, {}),
    "R42": (TrustDecisionPolicy, {}),
}


def _reference_row(arm: str, case: str) -> tuple[float, str] | None:
    if arm in ("R38", "HOLD", "M46"):
        study = json.loads((ROOT / "evidence/R38_COMPARISON.json").read_text(encoding="utf-8"))
        suite = "dev_small" if case in DEV_SMALL else "extra_train8"
        row = next(r for r in study[suite]["cases"] if r["case"] == case)
        expected = row["arms"][arm]
        return expected["metrics"][0], expected["actions"]
    if case not in DEV_SMALL:
        return None
    filename = "R42_RESULTS.json" if arm == "R42" else "R41_RESULTS.json"
    study = json.loads((ROOT / "evidence" / filename).read_text(encoding="utf-8"))
    row = next(r for r in study["cases"] if r["case"] == case)
    if arm not in row["arms"]:
        return None
    expected = row["arms"][arm]
    return expected["values"][0], expected["actions"]


def run(arm: str, case: str, steps: int) -> dict:
    from smart_buildings import evaluate

    scenario = SCENARIOS_DIR / case
    env = evaluate.load_hybrid_environment(scenario / "config.gin")
    env.metrics_path = None
    env._occupancy_normalization_constant = 125.0
    tracker = evaluate.SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
    meta = evaluate.create_building_meta_data(env, scenario)

    cls, kwargs = POLICIES[arm]
    action_hash = hashlib.sha256()

    class Recorded(cls):
        def get_action(self, obs):
            action = super().get_action(obs)
            action_hash.update(action["continuous_action"].tobytes())
            action_hash.update(action["discrete_action"].tobytes())
            return action

    policy = Recorded(meta, env.action_spec(), **kwargs)
    result = evaluate.run_policy(env, tracker, policy, steps)
    if result["num_steps"] != steps or policy.k != steps:
        raise RuntimeError(f"incomplete run: {result['num_steps']} / {steps}")
    if policy.stats.get("guarded_steps"):
        raise RuntimeError(f"controller fallback observed: {policy.stats['guarded_steps']}")
    loss = -result["total_reward"] / steps
    if not math.isfinite(loss):
        raise RuntimeError("non-finite reward")

    summary = {
        "case": case,
        "policy": arm,
        "steps": steps,
        "loss": loss,
        "actions": action_hash.hexdigest(),
        "closing_steps": getattr(policy, "closing_steps", 0),
        "coast_closed_ahus": getattr(policy, "coast_closed_ahus", 0),
    }
    if steps == FULL_STEPS:
        ref = _reference_row(arm, case)
        if ref is None:
            summary["reference_available"] = False
        else:
            ref_loss, ref_actions = ref
            summary["reference_available"] = True
            summary["delta_loss"] = loss - ref_loss
            summary["same_actions"] = summary["actions"] == ref_actions
    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", choices=tuple(POLICIES), default="R38")
    parser.add_argument("--case", choices=ALL_CASES, default=ALL_CASES[0])
    parser.add_argument("--steps", type=int, choices=(SMOKE_STEPS, FULL_STEPS), default=SMOKE_STEPS)
    args = parser.parse_args(argv)
    print(json.dumps(run(args.policy, args.case, args.steps), indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
