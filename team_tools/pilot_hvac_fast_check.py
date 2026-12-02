"""Reproduce selected closed-loop pilots with the compiled backend."""

from functools import partial
from pathlib import Path

from team_tools import pilot_hvac_readback as pilot
from team_tools.hvac_adaptive_readback import DispatchTuning
from team_tools.hvac_readback_fast import FastReadbackPolicy


def main():
    folder = Path(__file__).resolve().parent
    policy = partial(FastReadbackPolicy,
                     tuning=DispatchTuning(horizon=2, water_price=.025, fan_price=.12))
    pilot.main(
        windows={
            "DENVER": ("building_train_2/denver_8", "2023-11-08 05:00", 0, 144, ("fast_cold",)),
            "PHOENIX": ("building_train_4/phoenix_8", "2023-11-20 05:00", 0, 144, ("fast_warm",)),
        },
        extra_factories={"fast_cold": policy, "fast_warm": FastReadbackPolicy},
        extra_sources=tuple(folder / name for name in (
            "pilot_hvac_fast_check.py", "hvac_readback_fast.py", "hvac_dispatch_kernel.py",
            "hvac_response_kernel.py",
        )),
    )


if __name__ == "__main__":
    main()
