"""Frozen seven-window stop gate for the heat-trim research candidate."""

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import time

from team_tools import pilot_hvac_generated_unified as gen
from team_tools import pilot_hvac_readback as pilot
from team_tools import run_batch as rb
from team_tools.hvac_heat_trim import HeatTrimPolicy
from team_tools.pilot_hvac_unified import WINDOWS as SHIPPED


CONTROL = {
    "GENERATED_COLD": "hvac-unified-transfer-20261202-GENERATED_COLD",
    "FAIRBANKS": "hvac-readback-pilot-20261202-C",
    "GENERATED_WARM": "hvac-unified-transfer-20261202-GENERATED_WARM",
    "SINGAPORE": "hvac-readback-pilot-20261202-SINGAPORE-OCC",
    "DENVER": "hvac-cold-sweep-20261202-COLD_TRANSFER",
    "ATLANTA": "hvac-readback-pilot-20261202-ATLANTA",
    "PHOENIX": "hvac-readback-pilot-20261202-B",
}
ARM = "heat_trim"
LIMIT = .105


def read(path):
    return json.loads(path.read_bytes())


def trace(folder, arm):
    report = read(folder / "results.json")
    row = report["rows"][arm]
    path = folder / arm / "reward_components.csv"
    if report["status"] != "SHORT_DEV_PILOT" or sha256(path.read_bytes()).hexdigest() != row["reward_csv_sha256"]:
        raise ValueError(f"Unverified reward file: {path}")
    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    if len(rows) != row["steps"]:
        raise ValueError(f"Incomplete reward file: {path}")
    return row, [(r["timestamp"], r["total_occupancy"]) for r in rows]


def fingerprint(folder):
    receipt = read(folder / "inputs.json")
    pins = receipt["pins"]
    assets = {Path(p).name: h for p, h in pins.items()
              if Path(p).suffix in (".csv", ".npy", ".yaml") or p.replace("\\", "/").startswith("smart_buildings/")}
    effective = (folder / "dev_window.gin").read_text(encoding="utf-8")
    if receipt["scenario"].startswith(("building_0500/", "building_0501/")):
        prep = folder.with_name(folder.name + "-inputs") / "preparation.json"
        metadata = read(prep)
        effective = effective.replace(Path(metadata["effective"]).as_posix(), "<scenario>")
        assets["source_config.gin"] = metadata["source_config_sha256"]
    return receipt["scenario"], receipt["shifted"], receipt["steps"], effective, assets


def arm(case):
    windows = gen.WINDOWS if case in gen.WINDOWS else SHIPPED
    request = {case: (*windows[case][:4], (ARM,))}
    root = Path(__file__).resolve().parent
    sources = tuple(root / name for name in (
        "pilot_hvac_stop_gate.py", "hvac_heat_trim.py", "hvac_unified_policy.py",
        "hvac_water_reset.py", "hvac_readback_fast.py", "hvac_dispatch_kernel.py",
        "hvac_response_kernel.py",
    ))
    runner = gen.main if case in gen.WINDOWS else pilot.main
    options = {"factories" if case in gen.WINDOWS else "extra_factories": {ARM: HeatTrimPolicy}}
    runner(windows=request, extra_sources=sources, **options)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    artifacts = rb.REPO_ROOT / "artifacts"
    used_wall = sum(trace(artifacts / name, ARM)[0]["wall_s"] for name in (
        "hvac-heat-trim-20261202-FAIRBANKS", "hvac-heat-trim-20261202-GENERATED_COLD",
    ))
    rows = []
    outcome = "RUNNING"

    def save():
        subtotal = sum(r["loss"] for r in rows)
        rb.atomic_write_json(args.output / "decision.json", dict(
            status=outcome, completed=rows, limit=LIMIT, subtotal=subtotal,
            best_possible_mean=subtotal / len(CONTROL), attempts=2 + len(rows),
            wall_s=time.monotonic() - started + used_wall,
        ))

    save()
    for case, name in CONTROL.items():
        left = artifacts / name
        baseline, control_trace = trace(left, "stage1_v2")
        if baseline.get("policy_sha") != pilot.V2_SHA:
            raise ValueError(f"Unpinned V2 control: {left}")
        right = args.output / case
        seconds = 1500 - used_wall - (time.monotonic() - started)
        if seconds <= 0:
            outcome = "STOP_WALL_BUDGET"
            break
        try:
            subprocess.run([sys.executable, "-m", "team_tools.pilot_hvac_stop_gate",
                            "_arm", case, "--output", str(right)], check=True, timeout=seconds)
        except subprocess.TimeoutExpired:
            outcome = "STOP_WALL_BUDGET"
            break
        except subprocess.CalledProcessError:
            outcome = "STOP_RUN_FAILURE"
            break
        row, candidate_trace = trace(right, ARM)
        if fingerprint(left) != fingerprint(right) or control_trace != candidate_trace:
            outcome = "STOP_COMPARISON_MISMATCH"
            break
        rows.append(dict(case=case, loss=row["loss"], v2_loss=baseline["loss"], steps=row["steps"],
                         reward_csv_sha256=row["reward_csv_sha256"]))
        if row["loss"] > baseline["loss"] + 1e-12:
            outcome = "STOP_REGRESSION"
            break
        if sum(r["loss"] for r in rows) > LIMIT + 1e-12:
            outcome = "STOP_IMPOSSIBLE_MEAN"
            break
        save()
    else:
        outcome = "PASS_SHORT_GATE"
    save()
    print(outcome, flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "_arm":
        sys.argv.pop(1)
        arm(sys.argv[1])
    else:
        main()
