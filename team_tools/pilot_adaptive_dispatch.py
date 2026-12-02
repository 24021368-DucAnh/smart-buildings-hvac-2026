"""Short matched-start DEV comparison for the first adaptive dispatch candidate."""

from pathlib import Path

from team_tools import pilot_hvac_isolation as pilot
from team_tools import run_batch as rb
from team_tools.dataset import digest
from team_tools.hvac_adaptive_policy import AdaptiveDispatchPolicy


class TrackedDispatch(AdaptiveDispatchPolicy):
    def __init__(self, meta, spec):
        super().__init__(meta, spec)
        self.interventions = {"B": 0, "C": 0}


def main():
    pilot.PLANS["B"] = (
        pilot.PHOENIX, "2023-11-20 05:00", 0, 144, ("original", "dispatch"),
    )
    pilot.PLANS["C"] = (
        pilot.FAIRBANKS, "2023-01-12 05:00", 0, 144, ("original", "dispatch"),
    )
    source_pin, run_arm = rb.numeric_source_pin, pilot.run_arm
    policy = pilot.TeamHVACResearchPolicy

    def pinned():
        paths = [Path(__file__).resolve(), *(Path(__file__).with_name(name).resolve() for name in (
            "hvac_adaptive_policy.py", "hvac_zone_response.py", "hvac_thermal_dispatch.py",
        ))]
        return {**source_pin(), **{str(path): digest(path) for path in paths}}

    def run(folder, config, scenario_dir, warmup, steps, arm):
        if arm != "dispatch":
            return run_arm(folder, config, scenario_dir, warmup, steps, arm)
        instances = []

        def initialize(meta, spec):
            instances.append(TrackedDispatch(meta, spec))
            return instances[-1]

        pilot.TeamHVACResearchPolicy = initialize
        try:
            result, comparison = run_arm(folder, config, scenario_dir, warmup, steps, arm)
            result["fallback_steps"] = instances[0].fallback_steps
            result["identified_zones"] = int(sum(
                (row[-1].control_samples >= 12).sum() for row in instances[0].layouts
            ))
            return result, comparison
        finally:
            pilot.TeamHVACResearchPolicy = policy

    rb.numeric_source_pin, pilot.run_arm = pinned, run
    try:
        pilot.main()
    finally:
        rb.numeric_source_pin, pilot.run_arm = source_pin, run_arm


if __name__ == "__main__":
    main()
