"""Verify B05's action contract on the pinned DEV-SMALL B03 observations."""
import argparse
import json
from pathlib import Path
import subprocess
import time

import numpy as np
import yaml

from smart_buildings import evaluate
from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from smart_buildings.smart_control.environment.environment import is_discrete_setpoint
from team_tools.b05_precool import PIDWaterPrecoolResearchPolicy
from team_tools.dataset import digest
from team_tools.prestart_readiness import fixed_schedule_mask


ROOT = Path(__file__).resolve().parents[1]
BASE_SHA = "6fb101e6932ba4c106c8d0d289ac8fe55a29abef"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare_episode(corpus, entry, fingerprints):
    scenario = entry["scenario"]
    key = scenario.replace("/", "__")
    folder = corpus / "episodes" / key
    for name in ("metadata.json", "arrays.npz"):
        expected = fingerprints[f"dataset/episodes/{key}/{name}"]
        require(digest(folder / name) == expected == entry["files"][name], f"{scenario}: file hash")
    captured = read(folder / "metadata.json")
    require(captured["scenario"] == scenario and captured["split"] in ("train", "validation"), "out-of-scope episode")
    scenario_path = ROOT / "smart_buildings" / "training_scenarios" / scenario
    env = evaluate.load_hybrid_environment(scenario_path / "config.gin")
    meta = evaluate.create_building_meta_data(env, scenario_path)
    require(meta["observation_field_names"] == captured["observation_fields"], f"{scenario}: observation order")
    fields = meta["observation_field_names"]
    now_idx, soon_idx = (fields.index(field) for field in ("comfort_mode_now", "comfort_mode_soon"))
    hvac = env.building.simulator.hvac
    require(
        all(a._min_supply_air_static_pressure > 0 and a.max_air_flow_rate > 0 for a in hvac.air_handler.ahus)
        and all(v.min_damper_setting > 0 and v.max_air_flow_rate > 0 for v in hvac.vavs.values()),
        f"{scenario}: missing configured minimum airflow",
    )
    spec = env.action_spec()
    stock = PIDWaterResetPolicy(meta, spec)
    disabled = PIDWaterPrecoolResearchPolicy(meta, spec)
    candidate = PIDWaterPrecoolResearchPolicy(
        meta, spec, enabled=True, verified_minimum_airflow=True, action_names=env.action_names,
    )
    require(len(candidate._cooling_slots) == len(hvac.air_handler.ahus), f"{scenario}: incomplete AHU mapping")

    with np.load(folder / "arrays.npz", allow_pickle=False) as arrays:
        observations = arrays["observations"]
        cont = arrays["continuous_action"]
        discrete = arrays["discrete_action"]
        validity = arrays["observation_valid"]
    require(len(observations) == 8641 and len(cont) == len(discrete) == 8640, f"{scenario}: incomplete episode")
    require(validity.all(), f"{scenario}: raw-invalid observation")
    window = fixed_schedule_mask(observations[:, now_idx], observations[:, soon_idx])[:-1]
    discrete_names = [field for field in env.action_names if is_discrete_setpoint(field)]
    continuous_names = [field for field in env.action_names if not is_discrete_setpoint(field)]
    require(discrete_names == captured["discrete_fields"], f"{scenario}: discrete field order")
    require(continuous_names == captured["continuous_fields"], f"{scenario}: continuous field order")
    lower, upper = meta["comfort_temp_window"]
    expected = discrete.copy()
    for ahu in sorted(set(captured["zone_to_ahu"].values())):
        zones = [zone for zone, handler in captured["zone_to_ahu"].items() if handler == ahu]
        obs_indices = [fields.index(f"{zone}_zone_air_temperature_sensor") for zone in zones]
        zone_k = stock._denormalize_zone_temp(observations[:-1, obs_indices].astype(float))
        run_index = discrete_names.index(f"ahs_{ahu}_supervisor_run_command")
        supply_index = continuous_names.index(f"ahs_{ahu}_supply_air_temperature_setpoint")
        pressure_index = continuous_names.index(f"ahs_{ahu}_supply_air_static_pressure_setpoint")
        reheat = [continuous_names.index(f"{zone}_reheat_valve_percentage_command") for zone in zones]
        permitted = (
            window & (discrete[:, run_index] == 0)
            & (zone_k.min(axis=1) >= lower) & (zone_k.mean(axis=1) > upper)
            & (cont[:, supply_index] == -1) & (cont[:, pressure_index] == -1)
            & (cont[:, reheat] == -1).all(axis=1)
        )
        expected[permitted, run_index] = 1

    counts = dict(actions=0, ahu_bit_changes=0, changed_steps=0, first_changed_step=None)
    for step, obs in enumerate(observations[:-1]):
        base = stock.get_action(obs)
        off = disabled.get_action(obs)
        on = candidate.get_action(obs)
        for action_key, recorded in (("continuous_action", cont), ("discrete_action", discrete)):
            require(np.array_equal(base[action_key], recorded[step]), f"{scenario}:{step} stock differs from capture")
            require(np.array_equal(off[action_key], base[action_key]), f"{scenario}:{step} flag-off mismatch")
        require(np.array_equal(on["continuous_action"], base["continuous_action"]), f"{scenario}:{step} continuous changed")
        a, b = base["discrete_action"], on["discrete_action"]
        require(np.array_equal(b, expected[step]), f"{scenario}:{step} named-slot eligibility mismatch")
        changes = np.flatnonzero(a != b)
        require(
            not changes.size or (
                window[step] and stock.water_discrete_idx not in changes
                and (a[changes] == 0).all() and (b[changes] == 1).all()
            ),
            f"{scenario}:{step} intervention contract",
        )
        counts["actions"] += 1
        if changes.size:
            counts["changed_steps"] += 1
            counts["ahu_bit_changes"] += len(changes)
            if counts["first_changed_step"] is None:
                counts["first_changed_step"] = step
    return dict(scenario=scenario, split=captured["split"], schedule_steps=int(window.sum()), **counts)


def run(corpus, output):
    if output.exists():
        raise FileExistsError(output)
    wall, cpu = time.perf_counter(), time.process_time()
    subprocess.run(
        ["git", "diff", "--exit-code", BASE_SHA, "--", "smart_buildings"],
        cwd=ROOT, check=True, stdout=subprocess.DEVNULL,
    )
    fingerprints = read(ROOT / "team" / "B04_DIAGNOSTICS.json")["input_fingerprints"]
    receipt = corpus / "dataset.json"
    require(digest(receipt) == fingerprints["dataset/dataset.json"], "expected pinned B03 dataset")
    dataset = read(receipt)
    require(dataset["policy"] == "pid_water", "expected PID-water capture")
    suite = yaml.safe_load((ROOT / "configs" / "benchmark_manifest.yaml").read_text(encoding="utf-8"))["suites"]["dev_small"]
    selected = {f"{case['building']}/{case['weather']}" for case in suite["scenarios"]}
    entries = [entry for entry in dataset["episodes"] if entry["scenario"] in selected]
    require(len(entries) == 5 and {entry["scenario"] for entry in entries} == selected, "expected five DEV-SMALL episodes")
    rows = []
    for entry in entries:
        row = compare_episode(corpus, entry, fingerprints)
        rows.append(row)
        print(row, flush=True)
    report = dict(
        status="VERIFIED_OFFLINE_REPLAY", base_sha=BASE_SHA, dataset_sha256=digest(receipt),
        rule_sha256=digest(ROOT / "team_tools" / "b05_precool.py"), replay_sha256=digest(Path(__file__)),
        rows=rows, wall_s=time.perf_counter()-wall, process_cpu_s=time.process_time()-cpu,
        scope="Recorded PID-water observations and actions. The rule does not affect the recorded trajectory.",
        B05="OFF_IN_RELEASE", B06="OFF", holdout_accessed=False, new_simulator_steps=0,
    )
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    run(args.corpus, args.output)


if __name__ == "__main__":
    main()
