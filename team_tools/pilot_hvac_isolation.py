"""Short, paired DEV experiments with the stock reward and simulator."""

import argparse
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import time

import numpy as np
import pandas as pd

from smart_buildings import evaluate
from team_tools import run_batch as rb
from team_tools.audit_a_contract import A_SHA
from team_tools.benchmark import load_suite, scenario_key
from team_tools.build_kaggle_trial import policy_sources
from team_tools.dataset import digest
from team_tools.team_hvac_candidate import COMPOSER, TeamHVACResearchPolicy


PHOENIX = "building_train_4/phoenix_8"
FAIRBANKS = "building_train_1/fairbanks_1"
REGRET = "normalized_productivity_regret"
COST = "normalized_energy_cost"
CARBON = "normalized_carbon_emission"
PLANS = {
    "A": (PHOENIX, None, 0, 360, ("restore_idle_vav", "restore_precool", "restore_both")),
    "B": (PHOENIX, "2023-11-30 00:00", 84, 252, ("original", "b_only")),
    "C": (FAIRBANKS, "2023-01-12 00:00", 72, 168, ("original", "c_only")),
}


@lru_cache(maxsize=4)
def a_variant(arm):
    sources, records = policy_sources("candidate_a", A_SHA)
    source = next(s for s, r in zip(sources, records, strict=True)
                  if r["path"] == "team/policy/zone_controller.py")
    replacements = []
    if arm in ("restore_idle_vav", "restore_both"):
        replacements.append(("            if not ahu_on:\n                if reheat_idx",
                             "            if False and not ahu_on:\n                if reheat_idx"))
    if arm in ("restore_precool", "restore_both"):
        replacements.append(("                comfort_low = float(self.comfort_temp_window[0])\n"
                             "                if np.isfinite(comfort_low) and comfort_low < high:\n"
                             "                    low = max(low, comfort_low)",
                             "                low, high = self.comfort_temp_window"))
    if not replacements:
        raise ValueError(arm)
    for before, after in replacements:
        if source.count(before) != 1:
            raise ValueError("Pinned A ablation splice changed")
        source = source.replace(before, after)
    scope = {"__name__": "pinned_a_zone_ablation"}
    exec(compile(source, "zone_controller_" + arm, "exec"), scope)
    return scope["ZoneController"], sha256(source.encode()).hexdigest()


def trace_digest(obs, action, timestamp, reward):
    return (obs.tobytes() + action["continuous_action"].tobytes()
            + action["discrete_action"].tobytes()
            + str(timestamp).encode() + np.float64(reward).tobytes())


def run_arm(folder, config, scenario_dir, warmup, steps, arm):
    wall, cpu = time.perf_counter(), time.process_time()
    env = evaluate.load_hybrid_environment(config)
    try:
        env.metrics_path = None
        env._occupancy_normalization_constant = 125.0
        tracker = evaluate.SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
        meta = evaluate.create_building_meta_data(env, scenario_dir)
        spec = env.action_spec()
        policy = TeamHVACResearchPolicy(meta, spec)
        variant_hash = None
        if arm.startswith("restore_"):
            controller, variant_hash = a_variant(arm)
            policy.zone_controller = controller(meta)
        tracker.reset()
        obs = tracker.last_obs
        warm = sha256()
        moments = []
        for i in range(warmup + steps):
            if i == warmup:
                policy.persistent_cold_b = arm == "b_only"
                policy.heat_pressure_c = arm == "c_only"
            counts = policy.interventions.copy()
            action = evaluate.validate_action(policy.get_action(obs), spec)
            if (not np.isfinite(action["continuous_action"]).all()
                    or not (np.abs(action["continuous_action"]) <= 1).all()
                    or not np.isin(action["discrete_action"], [0, 1]).all()):
                raise ValueError("Invalid action")
            obs, _, terminated, truncated, _ = tracker.step(action)
            stamp = tracker.timestamps[-1]
            if i < warmup:
                warm.update(trace_digest(obs, action, stamp, tracker.rewards[-1]))
            elif counts != policy.interventions:
                moments.append(stamp.isoformat())
            if (terminated or truncated) and i != warmup + steps - 1:
                raise ValueError("Incomplete paired window")
        if len(tracker.rewards) != warmup + steps:
            raise ValueError("Incorrect step count")
        evaluate.save_data(tracker, folder, arm)
        records = pd.DataFrame(tracker.reward_components).iloc[warmup:]
        rewards = np.asarray(tracker.rewards[warmup:])
        if len(records) != steps or not np.isfinite(records[[REGRET, COST, CARBON]]).all().all():
            raise ValueError("Invalid evaluator records")
        manifest = dict(
            warmup=warmup, warmup_trace_sha256=warm.hexdigest(), steps=steps,
            start=tracker.timestamps[warmup].isoformat(), end=tracker.timestamps[-1].isoformat(),
            loss=abs(float(rewards.mean())), regret=-float(records[REGRET].sum()),
            cost=float(records[COST].sum()), carbon=float(records[CARBON].sum()),
            occupied_steps=int((records.total_occupancy > 0).sum()),
            interventions=policy.interventions, first_interventions=moments[:8],
            variant_sha256=variant_hash, wall_s=time.perf_counter() - wall,
            cpu_s=time.process_time() - cpu,
            reward_csv_sha256=digest(folder / arm / "reward_components.csv"),
        )
        comparison = (list(tracker.timestamps[warmup:]), list(tracker.occupancy[warmup:]),
                      manifest["warmup_trace_sha256"])
        return manifest, comparison
    finally:
        env.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=PLANS)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    path, shifted, warmup, steps, arms = PLANS[args.task]
    args.output.mkdir(parents=True, exist_ok=False)
    _, pairs = load_suite(rb.DEFAULT_MANIFEST, "dev_small", rb.REPO_ROOT)
    pair, = [p for p in pairs if scenario_key(p) == path]
    source_dir = rb.DEFAULT_SCENARIOS / path
    config = source_dir / "config.gin"
    pins = rb.numeric_source_pin()
    pins.update(rb.scenario_input_pin(rb.DEFAULT_SCENARIOS, [pair]))
    for file in (Path(__file__), COMPOSER, Path(__file__).with_name("team_hvac_candidate.py"),
                 rb.DEFAULT_MANIFEST, rb.REPO_ROOT / "uv.lock"):
        pins[str(file)] = digest(file)
    if shifted:
        source, edits = re.subn(r"(?m)^start_timestamp = '[^']+'$",
                                f"start_timestamp = '{shifted}'", config.read_text("utf-8"))
        if edits != 1:
            raise ValueError("Missing or ambiguous date binding")
        config = args.output / "dev_window.gin"
        config.write_text(source, encoding="utf-8")
        pins[str(config.resolve())] = digest(config)
    rb.atomic_write_json(args.output / "inputs.json", dict(
        task=args.task, start=datetime.now().astimezone().isoformat(), scenario=path,
        shifted=shifted, warmup=warmup, steps=steps, arms=arms, a_sha=A_SHA,
        a_sources=policy_sources("candidate_a", A_SHA)[1], pins=pins,
    ))
    prior = None
    results = {}
    try:
        for arm in arms:
            result, check = run_arm(args.output, config, source_dir, warmup, steps, arm)
            if prior is not None and prior != check:
                raise ValueError("Paired inputs diverged")
            prior = check
            rb.verify_numeric_pin(pins)
            results[arm] = result
            rb.atomic_write_json(args.output / "results.json", dict(
                status="SHORT_DEV_PILOT" if len(results) == len(arms) else "PARTIAL",
                task=args.task, scenario=path, rows=results,
            ))
            print(args.task, arm, json.dumps(result), flush=True)
    except (Exception, KeyboardInterrupt) as error:
        rb.atomic_write_json(args.output / "failure.json", dict(
            status="FAILED_OR_INTERRUPTED", error=repr(error), completed=list(results),
        ))
        raise


if __name__ == "__main__":
    main()
