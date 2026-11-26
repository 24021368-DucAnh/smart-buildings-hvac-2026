"""Audit 30-minute prestart opportunities in the pinned B03 DEV-SMALL corpus."""

import argparse
import json
from pathlib import Path
import subprocess
import time

import numpy as np
import yaml

from team_tools.dataset import digest, validate_arrays

HORIZON_STEPS = 6
SOON_STEPS = 12
DAMPER_FLOOR = 0.1
TOLERANCE = 1e-6


def prestart_mask(now, soon, steps):
    """Select complete windows ending just before observed comfort starts."""
    if (
        now.ndim != 1 or now.shape != soon.shape or steps < 1
        or not np.isin(now, [0, 1]).all() or not np.isin(soon, [0, 1]).all()
    ):
        raise ValueError("Invalid comfort flags or horizon")
    starts = np.flatnonzero((now[:-1] == 0) & (now[1:] == 1)) + 1
    counts = dict(starts=int(len(starts)), full_windows=0, truncated=0, flag_mismatch=0)
    mask = np.zeros(len(now), dtype=bool)
    for start in starts:
        first = start - steps
        if first < 0:
            counts["truncated"] += 1
        elif now[first:start].any() or not soon[first:start].all():
            counts["flag_mismatch"] += 1
        else:
            counts["full_windows"] += 1
            mask[first:start] = True
    return mask, counts


def fixed_schedule_mask(now, soon):
    """Replay the fixed prestart schedule with only observations seen so far."""
    mask = np.zeros(len(now), dtype=bool)
    lead_started = None
    # Start at 1 so an episode that opens mid-window cannot fabricate a rise.
    for step in range(1, len(now)):
        if now[step] or not soon[step]:
            lead_started = None
        elif not soon[step - 1]:
            lead_started = step
        if lead_started is not None:
            age = step - lead_started
            mask[step] = SOON_STEPS - HORIZON_STEPS <= age < SOON_STEPS
    return mask


def audit_episode(arrays, meta):
    fields = {name: i for i, name in enumerate(meta["observation_fields"])}
    flags = [fields["comfort_mode_now"], fields["comfort_mode_soon"]]
    observations = arrays["observations_native"]
    if not arrays["observation_valid"][:, flags].all():
        raise ValueError("Missing comfort observation")
    now, soon = observations[:, flags].T
    if not np.array_equal(soon[:-SOON_STEPS], now[SOON_STEPS:]):
        raise ValueError("Comfort soon must equal observed schedule 60 minutes ahead")
    obs_mask, window_counts = prestart_mask(now, soon, HORIZON_STEPS)
    mask = obs_mask[:-1]
    fixed = fixed_schedule_mask(now, soon)[:-1]

    discrete = {name: i for i, name in enumerate(meta["discrete_fields"])}
    continuous = {name: i for i, name in enumerate(meta["continuous_fields"])}
    actions = arrays["continuous_action_native"][mask]
    run = arrays["discrete_action"][mask]
    minimum = np.asarray(meta["continuous_native_min"])
    ahus = sorted(set(meta["zone_to_ahu"].values()))
    ahu_on = run[:, [discrete[f"ahs_{ahu}_supervisor_run_command"] for ahu in ahus]] == 1
    pump_off = run[:, discrete["hws_supervisor_run_command"]] == 0

    counts = dict(ahu_steps=int(ahu_on.size), ahu_off_steps=int((~ahu_on).sum()),
                  ahu_off_with_min_temperature_and_pressure=0, ahu_off_with_reheat_command=0,
                  ahu_off_with_reheat_command_and_pump_on=0, ahu_off_with_damper_above_floor=0)
    for i, ahu in enumerate(ahus):
        off = ~ahu_on[:, i]
        temp = continuous[f"ahs_{ahu}_supply_air_temperature_setpoint"]
        pressure = continuous[f"ahs_{ahu}_supply_air_static_pressure_setpoint"]
        min_temp = np.isclose(actions[:, temp], minimum[temp], rtol=0, atol=TOLERANCE)
        min_pressure = np.isclose(actions[:, pressure], minimum[pressure], rtol=0, atol=TOLERANCE)
        zones = [zone for zone in meta["zone_ids"] if meta["zone_to_ahu"][zone] == ahu]
        reheat = [continuous[f"{zone}_reheat_valve_percentage_command"] for zone in zones]
        damper = [continuous[f"{zone}_supply_air_damper_percentage_command"] for zone in zones]
        heat_requested = np.any(actions[:, reheat] > TOLERANCE, axis=1)
        damper_open = np.any(actions[:, damper] > DAMPER_FLOOR + TOLERANCE, axis=1)
        counts["ahu_off_with_min_temperature_and_pressure"] += int((off & min_temp & min_pressure).sum())
        counts["ahu_off_with_reheat_command"] += int((off & heat_requested).sum())
        counts["ahu_off_with_reheat_command_and_pump_on"] += int((off & heat_requested & ~pump_off).sum())
        counts["ahu_off_with_damper_above_floor"] += int((off & damper_open).sum())

    return dict(scenario=meta["scenario"], split=meta["split"], **window_counts,
                prestart_steps=int(mask.sum()), fixed_schedule_steps=int(fixed.sum()),
                fixed_schedule_mismatches=int((mask != fixed).sum()), ahus=len(ahus), **counts,
                pump_off_steps=int(pump_off.sum()),
                pump_off_with_any_ahu_on=int((pump_off & ahu_on.any(axis=1)).sum()))


def run(root, output):
    wall = time.perf_counter()
    cpu = time.process_time()
    repo = Path(__file__).resolve().parents[1]
    manifest_path = repo / "configs/benchmark_manifest.yaml"
    benchmark = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    suite = benchmark["suites"]["dev_small"]
    selected = {f"{row['building']}/{row['weather']}" for row in suite["scenarios"]}
    reference = json.loads((repo / "team/B04_DIAGNOSTICS.json").read_text(encoding="utf-8"))
    receipt_path = root / "dataset.json"
    fingerprints = reference["input_fingerprints"]
    receipt_hash = digest(receipt_path)
    if receipt_hash != fingerprints["dataset/dataset.json"]:
        raise ValueError("Expected the B04-pinned B03 receipt")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    episodes = [entry for entry in receipt["episodes"] if entry["scenario"] in selected]
    if len(episodes) != 5 or {entry["scenario"] for entry in episodes} != selected:
        raise ValueError("Expected exactly five DEV-SMALL episodes")
    if receipt["policy"] != "pid_water" or receipt["benchmark_manifest_sha256"] != digest(manifest_path):
        raise ValueError("Unexpected provisional policy or benchmark manifest")
    verified = {"dataset/dataset.json": receipt_hash}
    rows = []
    for entry in episodes:
        directory = entry["scenario"].replace("/", "__")
        if directory != entry["directory"] or entry["status"] != "SUCCEEDED_FULL":
            raise ValueError("Unexpected episode receipt")
        folder = root / "episodes" / directory
        for name in ("metadata.json", "arrays.npz", "episode.json", "quality.json"):
            key = f"dataset/episodes/{directory}/{name}"
            actual = digest(folder / name)
            if actual != entry["files"][name] or actual != fingerprints[key]:
                raise ValueError(f"Input hash mismatch: {key}")
            verified[key] = actual
        meta = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
        if meta["scenario"] != entry["scenario"] or meta["split"] not in {"train", "validation"}:
            raise ValueError("Wrong scenario or split")
        with np.load(folder / "arrays.npz", allow_pickle=False) as archive:
            arrays = {name: archive[name] for name in archive.files}
        validate_arrays(arrays, meta)
        rows.append(audit_episode(arrays, meta))
        del arrays
    report = dict(
        status="VERIFIED_OFFLINE_READINESS", base_status="NOT_LOCKED", provisional_policy="pid_water",
        repo_head=subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip(),
        audit_script_sha256=digest(Path(__file__)), benchmark_manifest_sha256=digest(manifest_path),
        dataset_id=receipt["dataset_id"], dataset_producer_sha=receipt["source_sha"],
        source_url="https://github.com/smart-buildings-2026/starter-kit",
        upstream_sha=benchmark["upstream_sha"],
        upstream_license="Apache-2.0", input_hashes=verified,
        horizon_steps=HORIZON_STEPS, observation_soon_steps=SOON_STEPS,
        cohort="Six complete steps preceding observed comfort onset, audit only",
        actions="Provisional PID-water commands; no realized added heat or control gain measured",
        scenarios=rows, B05="OFF", holdout_accessed=False, generated_accessed=False, model_fit=False,
        simulator_steps=0, control_score="NOT RUN", workers=1, wall_s=time.perf_counter() - wall,
        process_cpu_s=time.process_time() - cpu, ai_assistance="Codex implemented and executed the audit",
        human_person_hours=None,
    )
    with output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = run(args.corpus, args.output)
    print(json.dumps(report["scenarios"], indent=2))


if __name__ == "__main__":
    main()
