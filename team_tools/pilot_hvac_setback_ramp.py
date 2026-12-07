"""Follow-up ablation on the same cold evening and occupied morning."""

from functools import partial
from pathlib import Path

from team_tools import pilot_hvac_readback as pilot
from team_tools.hvac_setback_ramp import RampedSetbackPolicy


def main():
    root = Path(__file__).resolve().parent
    pilot.main(
        windows={"COLD_FULL_DAY": (
            "building_train_1/fairbanks_1", "2023-01-11 17:00", 0, 288,
            ("ramp", "shallow_ramp"),
        )},
        extra_factories={"ramp": RampedSetbackPolicy,
                         "shallow_ramp": partial(RampedSetbackPolicy, shallow=True)},
        extra_sources=tuple(root / name for name in (
            "pilot_hvac_setback_ramp.py", "hvac_setback_ramp.py", "hvac_unified_policy.py",
            "hvac_water_reset.py", "hvac_readback_fast.py", "hvac_dispatch_kernel.py",
            "hvac_response_kernel.py",
        )),
    )


if __name__ == "__main__":
    main()
