"""Predeclared short screens for the unified controller and off-hours variant."""

from functools import partial
from pathlib import Path

from team_tools import pilot_hvac_readback as pilot
from team_tools.hvac_unified_policy import UnifiedDispatchPolicy


WINDOWS = {
    "FAIRBANKS": ("building_train_1/fairbanks_1", "2023-01-12 05:00", 0, 144, ("unified",)),
    "DENVER": ("building_train_2/denver_8", "2023-11-08 05:00", 0, 144, ("unified",)),
    "PHOENIX": ("building_train_4/phoenix_8", "2023-11-20 05:00", 0, 144, ("unified",)),
    "ATLANTA": ("building_train_5/atlanta_6", "2023-08-21 05:00", 0, 144, ("unified",)),
    "SINGAPORE": ("building_train_7/singapore_6", "2023-09-05 05:00", 0, 144, ("unified",)),
    "COLD_FULL_DAY": ("building_train_1/fairbanks_1", "2023-01-11 17:00", 0, 288,
                      ("stage1_v2", "unified", "setback")),
}


def main():
    root = Path(__file__).resolve().parent
    pilot.main(
        windows=WINDOWS,
        extra_factories={"unified": UnifiedDispatchPolicy,
                         "setback": partial(UnifiedDispatchPolicy, setback=True)},
        extra_sources=tuple(root / name for name in (
            "pilot_hvac_unified.py", "hvac_unified_policy.py", "hvac_water_reset.py",
            "hvac_readback_fast.py", "hvac_dispatch_kernel.py", "hvac_response_kernel.py",
        )),
    )


if __name__ == "__main__":
    main()
