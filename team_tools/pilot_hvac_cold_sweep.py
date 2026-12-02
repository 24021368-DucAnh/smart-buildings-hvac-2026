"""Fixed small thermal dispatch ablation, with a separate cold-day transfer check."""

from functools import partial
from pathlib import Path

from team_tools import pilot_hvac_readback as pilot
from team_tools.hvac_adaptive_readback import DispatchTuning, ReadbackDispatchPolicy


SETTINGS = {
    "horizon2": DispatchTuning(horizon=2),
    "lower_energy_penalty": DispatchTuning(water_price=.025, fan_price=.12),
    "combined": DispatchTuning(horizon=2, water_price=.025, fan_price=.12),
}
VARIANTS = tuple(SETTINGS)
WINDOWS = {
    "FAIRBANKS": ("building_train_1/fairbanks_1", "2023-01-12 05:00", 0, 144,
                  ("readback", *VARIANTS)),
    "COLD_TRANSFER": ("building_train_2/denver_8", "2023-11-08 05:00", 0, 144,
                      ("stage1_v2", "original", "adaptive", "readback", *VARIANTS)),
}


def main():
    pilot.main(
        windows=WINDOWS,
        extra_factories={name: partial(ReadbackDispatchPolicy, tuning=settings)
                         for name, settings in SETTINGS.items()},
        extra_sources=(Path(__file__).resolve(),),
    )


if __name__ == "__main__":
    main()
