"""Predeclared generated DEV checks on buildings outside prior pilot runs."""

from pathlib import Path

from team_tools import pilot_hvac_generated_unified as generated
from team_tools.hvac_unified_policy import UnifiedDispatchPolicy


WINDOWS = {
    "COLD_0502": ("building_0502/fairbanks_3", "2023-03-27 05:00", 0, 144,
                  ("stage1_v2", "unified")),
    "WARM_0504": ("building_0504/singapore_2", "2023-03-20 05:00", 0, 144,
                  ("stage1_v2", "unified")),
}


def main():
    root = Path(__file__).resolve().parent
    source = generated.SOURCE
    generated.SOURCE = root.parent / "data/generated/generated_dev/scenarios"
    try:
        generated.main(
            windows=WINDOWS, factories={"unified": UnifiedDispatchPolicy},
            extra_sources=(Path(__file__).resolve(),),
        )
    finally:
        generated.SOURCE = source


if __name__ == "__main__":
    main()
