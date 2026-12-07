"""Short plant ablation on the best previous cold-window policy."""

from pathlib import Path

from team_tools import pilot_hvac_readback as pilot
from team_tools.hvac_water_reset import WaterResetAdaptivePolicy


def main():
    pilot.main(
        windows={"FAIRBANKS": ("building_train_1/fairbanks_1", "2023-01-12 05:00", 0, 144,
                              ("adaptive", "pump_reset"))},
        extra_factories={"pump_reset": WaterResetAdaptivePolicy},
        extra_sources=(Path(__file__).resolve(), Path(__file__).with_name("hvac_water_reset.py")),
    )


if __name__ == "__main__":
    main()
