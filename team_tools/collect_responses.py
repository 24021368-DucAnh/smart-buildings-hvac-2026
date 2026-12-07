"""Resumable Stage1 research collection using B03 transition validation."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import uuid4

from team_tools import collect_transitions as b03
from team_tools.dataset import digest
from team_tools.run_batch import atomic_write_json, THREAD_LIMITS
from team_tools.stage1_benchmark import STAGE1, BASE, git_bytes

CASES = ("fairbanks_1", "denver_8", "phoenix_8")
CONFIGS = {"stage1-v2": None, "worst-current": 1.5, "worst-1p2": 1.2, "worst-1p8": 1.8}
PLAN = b03.REPO / "configs/dataset_manifest.yaml"
OUTPUT = b03.REPO / "data/generated/trajectories/stage1-response-pilot-01"
STEPS = 1152
FILES = ("arrays.npz", "metadata.json", "quality.json", "episode.json", "responses.csv", "zones.csv", "response.json")


def read(path):
    return json.loads(path.read_bytes())


def write_csv(path, rows):
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


class ResearchPolicy:
    def __init__(self, name):
        from team_tools.build_kaggle_trial import checkpoint_engine
        from team_tools.worst_zone_research import WorstZoneStage1

        threshold = CONFIGS[name]
        parent = checkpoint_engine(STAGE1)
        self.name = name
        self.configuration = dict(base_ref=STAGE1, threshold_K=threshold,
                                  cap_K=0.40 if threshold is not None else None,
                                  persistence_steps=2 if threshold is not None else None,
                                  B05="OFF", B06="OFF")
        self.policy_class = parent if threshold is None else WorstZoneStage1(parent, threshold=threshold)
        self.counts = []

    def record_action(self, policy):
        self.counts.append(getattr(policy, "guard_interventions", 0))

    def save_response(self, output, env, tracker, policy, arrays, meta):
        import numpy as np

        rows = tracker.reward_components
        counts = np.diff([0, *self.counts])
        assert len(rows) == len(counts) == meta["expected_steps"]
        assert np.all(counts >= 0)
        write_csv(output / "responses.csv", [
            {**row, "transition": i, "timestamp": str(arrays["timestamps"][i + 1]),
             "guard_interventions": int(counts[i])}
            for i, row in enumerate(rows)
        ])
        temperatures = arrays["zone_temperature_K"]
        valid = np.asarray(arrays["target_valid"], dtype=bool)
        bands = np.asarray([env.building.simulator.hvac.schedule.get_temperature_window(t)
                            for t in tracker.timestamps])
        deviation = np.maximum(bands[:, :1] - temperatures[1:], 0) + np.maximum(temperatures[1:] - bands[:, 1:], 0)
        zone_rows = []
        for index, zone in enumerate(meta["zone_ids"]):
            mask5 = (counts > 0) & valid[:, index]
            mask30 = (counts[:-5] > 0) & np.logical_and.reduce(
                [valid[offset:len(valid)-5+offset, index] for offset in range(6)]
            )
            delta5 = (temperatures[1:, index] - temperatures[:-1, index])[mask5]
            delta30 = (temperatures[6:, index] - temperatures[:-6, index])[mask30]
            zone_rows.append(dict(zone=zone, samples_5m=len(delta5), samples_30m=len(delta30),
                                  mean_delta_5m_K=float(delta5.mean()) if len(delta5) else None,
                                  mean_delta_30m_K=float(delta30.mean()) if len(delta30) else None,
                                  out_of_band_K_minutes=float(deviation[valid[:, index], index].sum() * 5)))
        write_csv(output / "zones.csv", zone_rows)
        atomic_write_json(output / "response.json", dict(
            scenario=meta["scenario"], configuration=self.name, threshold_K=self.configuration["threshold_K"],
            steps=len(rows), guard_interventions=int(counts.sum()), active_steps=int(np.count_nonzero(counts)),
            loss_prefix=abs(float(arrays["rewards"].sum(dtype=np.float64))) / len(rows),
            regret=-sum(row["normalized_productivity_regret"] for row in rows),
            energy_cost=sum(row["normalized_energy_cost"] for row in rows),
            carbon=sum(row["normalized_carbon_emission"] for row in rows),
            out_of_band_K_minutes=sum(row["out_of_band_K_minutes"] for row in zone_rows),
        ))


def worker(case, config, out, pin):
    plan = b03.load_plan(PLAN, b03.REPO, validate_sources=False)
    index, = [i for i, e in enumerate(plan["episodes"]) if e["weather"] == case and e["split"] == "train"]
    result = b03.collect_episode(PLAN, index, STEPS, out, pin, research=ResearchPolicy(config))
    if result == 0:
        atomic_write_json(out / "completed.json", {name: digest(out / name) for name in FILES})
    return result


def collect(workers):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(OUTPUT / "queue.lock", timeout=0) as lock:
        lock.execute("BEGIN IMMEDIATE")
        git_bytes("diff", "--exit-code", BASE, "--", "smart_buildings")
        jobs = [(case, config) for case in CASES for config in CONFIGS]
        plan = b03.load_plan(PLAN, b03.REPO, validate_sources=False)
        pin = b03.make_source_pin(PLAN, episodes=[row for row in plan["episodes"] if row["weather"] in CASES])
        for path in (Path(__file__), Path(__file__).with_name("worst_zone_research.py"),
                     Path(__file__).with_name("build_kaggle_trial.py")):
            pin["files"][path.relative_to(b03.REPO).as_posix()] = digest(path)
        pin["stage1_ref"] = STAGE1
        pin_path = OUTPUT / "source_pin.json"
        if pin_path.exists() and read(pin_path) != pin:
            raise RuntimeError("Campaign source changed; preserve its results and choose a new campaign output.")
        atomic_write_json(pin_path, pin)

        def completed(job):
            base = OUTPUT.joinpath(*job)
            for marker in sorted(base.glob("*/episode/completed.json")):
                expected = read(marker)
                if set(expected) == set(FILES) and all(digest(marker.parent / name) == expected[name] for name in FILES):
                    return marker.parent
            return None

        def run(job):
            if completed(job):
                return True
            attempt = OUTPUT.joinpath(*job, uuid4().hex)
            attempt.mkdir(parents=True)
            with (attempt / "worker.log").open("x", encoding="utf-8") as log:
                try:
                    result = subprocess.run(
                        [sys.executable, "-m", "team_tools.collect_responses", "--worker", *job,
                         str(attempt / "episode"), str(pin_path)],
                        cwd=b03.REPO, env={**os.environ, **THREAD_LIMITS, "PYTHONHASHSEED":"0", "PYTHONUTF8":"1"},
                        stdout=log, stderr=subprocess.STDOUT, timeout=420,
                    ).returncode
                except subprocess.TimeoutExpired:
                    result = 124
            atomic_write_json(attempt / "attempt.json", dict(exit=result))
            print(*job, "OK" if result == 0 else f"FAILED ({result})", flush=True)
            return result == 0

        pending = [job for job in jobs if not completed(job)]
        if pending:
            run(pending.pop(0))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(run, pending))
        summaries = []
        for job in jobs:
            episode = completed(job)
            if episode:
                summaries.append({**read(episode / "response.json"), "episode": episode.relative_to(OUTPUT).as_posix()})
        if summaries:
            controls = {row["scenario"]: row["loss_prefix"] for row in summaries if row["configuration"] == "stage1-v2"}
            for row in summaries:
                control = controls.get(row["scenario"])
                row["delta_vs_v2"] = None if control is None else row["loss_prefix"] - control
            write_csv(OUTPUT / "reaction_table.csv", summaries)
        print(f"{len(summaries)}/{len(jobs)} verified", flush=True)
        return 0 if len(summaries) == len(jobs) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, choices=(1, 2, 3, 4), default=1)
    parser.add_argument("--worker", nargs=4, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        case, config, out, pin = args.worker
        return worker(case, config, Path(out), Path(pin))
    return collect(args.workers)


if __name__ == "__main__":
    raise SystemExit(main())
