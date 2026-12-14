"""Replay one R38 study arm locally. Each invocation starts a fresh simulator."""
import argparse
import hashlib
import json
import math

from team.research.nmindui_20261209.heat_forecast import Team3HeatForecastPolicy
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy
from team_tools.measurements import STEPS, check, read
from team_tools.run_batch import DEFAULT_SCENARIOS, REPO_ROOT
from team_tools.run_nmindui_pressure import ROSTER, SMOKE_STEPS

CASES = ROSTER + ("building_train_8/fairbanks_8", "building_train_8/denver_6")


def run(arm, case, steps):
    from smart_buildings import evaluate

    scenario = DEFAULT_SCENARIOS / case
    env = evaluate.load_hybrid_environment(scenario / "config.gin")
    env.metrics_path = None
    env._occupancy_normalization_constant = 125.0
    tracker = evaluate.SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
    meta = evaluate.create_building_meta_data(env, scenario)
    base = Team3RecoveryPolicy if arm == "M46" else Team3HeatForecastPolicy
    actions = hashlib.sha256()

    class Recorded(base):
        def get_action(self, obs):
            action = super().get_action(obs)
            for field in ("continuous_action", "discrete_action"):
                actions.update(action[field].tobytes())
            return action

    options = {"method": "hold"} if arm == "HOLD" else {}
    policy = Recorded(meta, env.action_spec(), **options)
    result = evaluate.run_policy(env, tracker, policy, steps)
    check(result["num_steps"] == policy.k == steps, "incomplete run")
    check(not policy.stats.get("guarded_steps"), "controller fallback")
    loss = -result["total_reward"] / steps
    check(math.isfinite(loss), "invalid reward")
    summary = dict(case=case, policy=arm, steps=steps, loss=loss, actions=actions.hexdigest(),
                   closes=getattr(policy, "closing_steps", 0))
    if steps == STEPS:
        study = read(REPO_ROOT / "evidence/R38_COMPARISON.json")
        suite = "dev_small" if case in ROSTER else "extra_train8"
        row, = [r for r in study[suite]["cases"] if r["case"] == case]
        expected = row["arms"][arm]
        summary.update(delta_loss=loss-expected["metrics"][0],
                       same_actions=summary["actions"] == expected["actions"])
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", choices=("R38", "HOLD", "M46"), default="R38")
    parser.add_argument("--case", choices=CASES, default=CASES[0])
    parser.add_argument("--steps", type=int, choices=(SMOKE_STEPS, STEPS), default=SMOKE_STEPS)
    args = parser.parse_args()
    print(json.dumps(run(args.policy, args.case, args.steps), indent=2, allow_nan=False))
