"""Two short building-disjoint generated DEV windows with frozen policy choices."""

import argparse
from pathlib import Path

from team_tools import pilot_hvac_isolation as isolation
from team_tools import pilot_hvac_readback as pilot
from team_tools import run_batch as rb
from team_tools.benchmark import load_suite, scenario_key
from team_tools.hvac_unified_policy import UnifiedDispatchPolicy
from team_tools.prepare_scenarios import prepare_pair


ARMS = ("stage1_v2", "original", "unified")
WINDOWS = {
    "GENERATED_COLD": ("building_0501/fairbanks_3", "2023-03-27 05:00", 0, 144, ARMS),
    "GENERATED_WARM": ("building_0500/atlanta_4", "2023-05-30 05:00", 0, 144, ARMS),
}
SOURCE = (rb.REPO_ROOT / "artifacts/b08-member-b-20261201-01/package/workspace"
          / "data/generated/generated_dev/scenarios")


def main(*, windows=None, factories=None, extra_sources=()):
    windows = WINDOWS if windows is None else windows
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=windows)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    scenario = windows[args.task][0]
    _, declared = load_suite(rb.DEFAULT_MANIFEST, "generated_dev", rb.REPO_ROOT)
    matched = [pair for pair in declared if scenario_key(pair) == scenario]
    if len(matched) != 1:
        raise ValueError("Scenario must be declared exactly once in generated DEV")
    prepared = args.output.resolve().with_name(args.output.name + "-inputs")
    provenance = prepare_pair(SOURCE / scenario, prepared / scenario)
    rb.atomic_write_json(prepared / "preparation.json", dict(
        scenario=scenario, suite="generated_dev", **provenance,
    ))
    prior_paths = rb.DEFAULT_SCENARIOS
    prior_suite = isolation.load_suite
    rb.DEFAULT_SCENARIOS = prepared
    isolation.load_suite = lambda manifest, _suite, root: load_suite(
        manifest, "generated_dev", root
    )
    root = Path(__file__).resolve().parent
    try:
        pilot.main(
            windows=windows, extra_factories=factories or {"unified": UnifiedDispatchPolicy},
            extra_sources=(prepared / "preparation.json", *extra_sources, *(root / name for name in (
                "pilot_hvac_generated_unified.py", "hvac_unified_policy.py",
                "hvac_water_reset.py", "hvac_readback_fast.py",
                "hvac_dispatch_kernel.py", "hvac_response_kernel.py",
                "prepare_scenarios.py",
            ))),
        )
    finally:
        rb.DEFAULT_SCENARIOS = prior_paths
        isolation.load_suite = prior_suite


if __name__ == "__main__":
    main()
