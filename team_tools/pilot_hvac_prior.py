"""Matched ablation of learned constant and exterior-exposure priors."""

from functools import partial
import json
from pathlib import Path
import sys

from team_tools import pilot_hvac_generated_unified as gen
from team_tools import pilot_hvac_readback as pilot
from team_tools.hvac_prior_policy import PriorDispatchPolicy


ARMS = ("prior_median", "prior_geometry")
SHIPPED = {
    "FAIRBANKS": ("building_train_1/fairbanks_1", "2023-01-12 05:00", 0, 144, ARMS),
    "DENVER": ("building_train_2/denver_8", "2023-11-08 05:00", 0, 144, ARMS),
}
GENERATED = {key: (*value[:4], ARMS) for key, value in gen.WINDOWS.items()}


def main():
    task = sys.argv[1] if len(sys.argv) > 1 else None
    windows = GENERATED if task in GENERATED else SHIPPED
    if task not in windows:
        raise SystemExit(f"Select one task from {tuple(SHIPPED) + tuple(GENERATED)}")
    root = Path(__file__).resolve().parent
    config = root.parent / "artifacts/hvac-boot-priors-20261202.json"
    label = "pooled" if task in GENERATED else windows[task][0]
    profile = json.loads(config.read_bytes())["profiles"][label]
    factories = {name: partial(PriorDispatchPolicy, profile=profile, geometry_enabled=(i == 1))
                 for i, name in enumerate(ARMS)}
    pins = (config, *(root / name for name in (
        "pilot_hvac_prior.py", "hvac_prior_policy.py", "hvac_geometry_prior.py",
        "hvac_unified_policy.py", "hvac_water_reset.py", "hvac_readback_fast.py",
        "hvac_dispatch_kernel.py", "hvac_response_kernel.py",
    )))
    if task in GENERATED:
        gen.main(windows=windows, factories=factories, extra_sources=pins)
    else:
        pilot.main(windows=windows, extra_factories=factories, extra_sources=pins)


if __name__ == "__main__":
    main()
