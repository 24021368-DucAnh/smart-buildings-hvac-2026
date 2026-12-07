"""Test cold comfort trim without changing warm dispatch or plant settings."""

from pathlib import Path
import sys

from team_tools import pilot_hvac_generated_unified as gen
from team_tools import pilot_hvac_readback as pilot
from team_tools.hvac_heat_trim import HeatTrimPolicy
from team_tools.hvac_unified_policy import UnifiedDispatchPolicy


def main():
    root = Path(__file__).resolve().parent
    generated = len(sys.argv) > 1 and sys.argv[1] == "GENERATED_COLD"
    arm = "heat_trim"
    windows = ({"GENERATED_COLD": ("building_0501/fairbanks_3", "2023-03-28 05:00", 0, 144,
                                   ("unified", arm))}
               if generated else {"FAIRBANKS": (
                   "building_train_1/fairbanks_1", "2023-01-11 17:00", 0, 288, (arm,))})
    policies = {"unified": UnifiedDispatchPolicy, arm: HeatTrimPolicy}
    sources = tuple(root / file for file in (
        "hvac_heat_trim.py", "pilot_hvac_heat_trim.py", "hvac_unified_policy.py",
        "hvac_water_reset.py", "hvac_readback_fast.py",
        "hvac_dispatch_kernel.py", "hvac_response_kernel.py",
    ))
    if generated:
        gen.main(windows=windows, factories=policies, extra_sources=sources)
    else:
        pilot.main(windows=windows, extra_factories=policies, extra_sources=sources)


if __name__ == "__main__":
    main()
