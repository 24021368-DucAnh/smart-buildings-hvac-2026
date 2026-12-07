"""Compare original ComposerV3 and the joint proposal on two short DEV prefixes."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import time

import numpy as np
import pandas as pd

from smart_buildings import evaluate
from team_tools import run_batch as rb
from team_tools.audit_a_contract import A_SHA, CASES
from team_tools.benchmark import load_suite, scenario_key
from team_tools.build_kaggle_trial import policy_sources
from team_tools.dataset import digest
from team_tools.team_hvac_candidate import COMPOSER, TeamHVACResearchPolicy


STEPS = 360
PROPOSAL = dict(latest_a=True, persistent_cold_b=True, heat_pressure_c=True)


def run(output, pair, flags):
    scenario = scenario_key(pair)
    instances = []

    class Engine(TeamHVACResearchPolicy):
        name = "member_a"

        def __init__(self, meta, spec):
            super().__init__(meta, spec, **flags)
            instances.append(self)

        def get_action(self, obs):
            action = super().get_action(obs)
            cont, disc = action["continuous_action"], action["discrete_action"]
            if not (np.isfinite(cont).all() and (np.abs(cont) <= 1).all()
                    and np.isin(disc, [0, 1]).all()):
                raise ValueError("Invalid research action")
            return action

    before = evaluate.POLICY_MAP.get("member_a")
    wall, cpu = time.perf_counter(), time.process_time()
    evaluate.POLICY_MAP["member_a"] = Engine
    try:
        evaluate.main([
            "--policies", "member_a", "--scenarios-dir", str(rb.DEFAULT_SCENARIOS),
            "--results-dir", str(output), "--buildings", pair["building"],
            "--weathers", pair["weather"], "--steps", str(STEPS),
        ])
    finally:
        if before is None:
            evaluate.POLICY_MAP.pop("member_a")
        else:
            evaluate.POLICY_MAP["member_a"] = before
    folder = output / scenario / "member_a"
    summary, rewards = (folder / name for name in ("summary.json", "reward_components.csv"))
    saved = json.loads(summary.read_bytes())
    frame = pd.read_csv(rewards)
    columns = ["agent_reward", "normalized_productivity_regret",
               "normalized_energy_cost", "normalized_carbon_emission"]
    if (len(instances) != 1 or saved["total_steps"] != STEPS or len(frame) != STEPS
            or not frame.timestamp.is_unique or not np.isfinite(frame[columns]).all().all()):
        raise ValueError("Incomplete pilot output")
    values = frame[columns].sum()
    row = dict(steps=STEPS, loss=-float(values.iloc[0]) / STEPS,
               regret=-float(values.iloc[1]), cost=float(values.iloc[2]),
               carbon=float(values.iloc[3]), summary_sha256=digest(summary),
               reward_csv_sha256=digest(rewards), interventions=instances[0].interventions,
               wall_s=time.perf_counter() - wall, cpu_s=time.process_time() - cpu)
    return row, frame[["timestamp", "total_occupancy"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = datetime.now().astimezone().isoformat()
    _, suite = load_suite(rb.DEFAULT_MANIFEST, "dev_small", rb.REPO_ROOT)
    pairs = [p for p in suite if scenario_key(p).replace("/", "__") in CASES]
    if len(pairs) != len(CASES):
        raise ValueError("Missing declared pilot case")
    pins = rb.numeric_source_pin()
    pins.update(rb.scenario_input_pin(rb.DEFAULT_SCENARIOS, pairs))
    for path in (Path(__file__), COMPOSER, Path(__file__).with_name("team_hvac_candidate.py"),
                 rb.DEFAULT_MANIFEST, rb.REPO_ROOT / "uv.lock"):
        pins[str(path)] = digest(path)
    rb.atomic_write_json(args.output / "inputs.json", dict(
        started=started, steps=STEPS, a_sha=A_SHA, a_source=policy_sources("candidate_a", A_SHA)[1],
        pins=pins, proposal=PROPOSAL, B05="OFF", B06="OFF", holdout_closed=True,
    ))
    results = []
    try:
        for pair in pairs:
            key = scenario_key(pair)
            baseline, left = run(args.output / "original", pair, {})
            candidate, right = run(args.output / "joint", pair, PROPOSAL)
            pd.testing.assert_frame_equal(left, right)
            rb.verify_numeric_pin(pins)
            results.append(dict(scenario=key, original=baseline, joint=candidate))
            rb.atomic_write_json(args.output / "results.json", dict(
                status="SHORT_DEV_PILOT" if len(results) == len(pairs) else "PARTIAL_SHORT_DEV_PILOT",
                rows=results,
            ))
    except (Exception, KeyboardInterrupt) as error:
        rb.atomic_write_json(args.output / "failure.json", dict(
            status="FAILED_OR_INTERRUPTED", error=repr(error), completed_pairs=len(results),
        ))
        raise


if __name__ == "__main__":
    main()
