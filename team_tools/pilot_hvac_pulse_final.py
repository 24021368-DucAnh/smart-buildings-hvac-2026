"""Frozen two-window final pulse screen, with existing Unified controls."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time

from team_tools import pilot_hvac_generated_unified as gen
from team_tools import pilot_hvac_readback as pilot
from team_tools import run_batch as rb
from team_tools.hvac_pulse_policy import PulseDispatchPolicy
from team_tools.pilot_hvac_stop_gate import fingerprint, trace


WINDOWS = {
    "FAIRBANKS": ("building_train_1/fairbanks_1", "2023-01-11 17:00", 0, 288, ("pulse",)),
    "GENERATED_COLD": ("building_0501/fairbanks_3", "2023-03-28 05:00", 0, 144, ("pulse",)),
}
BASE = {
    "FAIRBANKS": "hvac-unified-pilot-20261202-v2-COLD_FULL_DAY",
    "GENERATED_COLD": "hvac-heat-trim-20261202-GENERATED_COLD",
}
BUDGET_S = 600
MIN_FAIRBANKS_GAIN = .05


def arm(case):
    root = Path(__file__).resolve().parent
    pins = tuple(root / name for name in ("pilot_hvac_pulse_final.py", "hvac_pulse_policy.py",
                                          "hvac_response_kernel.py"))
    runner = gen.main if case == "GENERATED_COLD" else pilot.main
    options = {"factories" if case == "GENERATED_COLD" else "extra_factories":
               {"pulse": PulseDispatchPolicy}}
    runner(windows=WINDOWS, extra_sources=pins, **options)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    rows = {}
    state = "STOP_UNVERIFIED"
    error = None
    try:
        for case, base in BASE.items():
            left = rb.REPO_ROOT / "artifacts" / base
            right = args.output / case
            control, original = trace(left, "unified")
            timeout = BUDGET_S - (time.monotonic() - start)
            if timeout <= 0:
                raise subprocess.TimeoutExpired(case, timeout)
            subprocess.run([sys.executable, "-m", "team_tools.pilot_hvac_pulse_final",
                            "_arm", case, "--output", str(right)], check=True, timeout=timeout)
            tested, compared = trace(right, "pulse")
            if fingerprint(left) != fingerprint(right) or original != compared:
                raise ValueError(f"Inputs or timeline mismatch: {case}")
            gain = 1 - tested["loss"] / control["loss"]
            rows[case] = dict(unified=control["loss"], pulse=tested["loss"], gain=gain,
                              steps=tested["steps"], occupied_steps=tested["occupied_steps"],
                              regret=tested["regret"], cost=tested["cost"], carbon=tested["carbon"],
                              reward_csv_sha256=tested["reward_csv_sha256"])
        state = ("PASS_PULSE_SCREEN" if rows["FAIRBANKS"]["gain"] >= MIN_FAIRBANKS_GAIN
                 and rows["GENERATED_COLD"]["gain"] >= 0 else "STOP_PULSE_SCREEN_FAILED")
    except subprocess.TimeoutExpired as e:
        state, error = "STOP_WALL_BUDGET", type(e).__name__
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as e:
        error = str(e)
    rb.atomic_write_json(args.output / "decision.json", dict(
        status=state, error=error, wall_s=time.monotonic()-start, rows=rows,
        budget=dict(wall_s=BUDGET_S, windows=2, workers=1),
        gate=dict(fairbanks_min_gain=MIN_FAIRBANKS_GAIN, generated_min_gain=0),
    ))
    print(state, error or "", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "_arm":
        sys.argv.pop(1)
        arm(sys.argv[1])
    else:
        main()
