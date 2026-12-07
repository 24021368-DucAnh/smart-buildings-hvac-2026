"""Compare pinned controls with readback dispatch on short DEV windows."""

from pathlib import Path

from team_tools import pilot_hvac_isolation as pilot
from team_tools import run_batch as rb
from team_tools.build_kaggle_trial import checkpoint_engine, policy_sources
from team_tools.dataset import digest
from team_tools.hvac_adaptive_policy import AdaptiveDispatchPolicy
from team_tools.hvac_adaptive_readback import ReadbackDispatchPolicy


V2_SHA = "e2c9ae5ae73917d55e37964726393e22ceb8e040"
ARMS = ("stage1_v2", "readback")
WINDOWS = {
    "B": (pilot.PHOENIX, "2023-11-20 05:00", 0, 144, ARMS),
    "C": (pilot.FAIRBANKS, "2023-01-12 05:00", 0, 144, ARMS),
    "SINGAPORE": ("building_train_7/singapore_6", "2023-09-04 05:00", 0, 144,
                  (*ARMS, "adaptive", "original")),
    "ATLANTA": ("building_train_5/atlanta_6", "2023-08-21 05:00", 0, 144,
                (*ARMS, "adaptive", "original")),
}


def main(*, windows=None, extra_factories=None, extra_sources=()):
    original_plans = dict(pilot.PLANS)
    pilot.PLANS.clear()
    pilot.PLANS.update(WINDOWS if windows is None else windows)
    source_pin, run_arm = rb.numeric_source_pin, pilot.run_arm
    original = pilot.TeamHVACResearchPolicy
    _, records = policy_sources("candidate_a", V2_SHA)
    v2_sources = {row["path"]: row["original_sha256"] for row in records}
    v2 = checkpoint_engine(V2_SHA)
    factories = {"stage1_v2": v2, "adaptive": AdaptiveDispatchPolicy,
                 "readback": ReadbackDispatchPolicy}
    factories.update(extra_factories or {})

    def pinned():
        paths = [Path(__file__).resolve(), *(Path(__file__).with_name(name).resolve() for name in (
            "hvac_adaptive_policy.py", "hvac_zone_response.py", "hvac_thermal_dispatch.py",
            "hvac_adaptive_readback.py", "hvac_lag_response.py", "hvac_lag_dispatch.py",
            "build_kaggle_trial.py",
        ))]
        return {**source_pin(), **{str(path): digest(path) for path in [*paths, *extra_sources]}}

    def run(folder, config, scenario_dir, warmup, steps, arm):
        if arm not in factories:
            return run_arm(folder, config, scenario_dir, warmup, steps, arm)
        engines = []

        def initialize(meta, spec):
            engine = factories[arm](meta, spec)
            if not hasattr(engine, "interventions"):
                engine.interventions = {"B": 0, "C": 0}
            engines.append(engine)
            return engine

        pilot.TeamHVACResearchPolicy = initialize
        try:
            row, comparison = run_arm(folder, config, scenario_dir, warmup, steps, arm)
            engine = engines[0]
            if arm != "stage1_v2":
                row["fallback_steps"] = engine.fallback_steps
            if arm == "stage1_v2":
                row["policy_sha"] = V2_SHA
                row["policy_source_sha256"] = v2_sources
            if isinstance(engine, ReadbackDispatchPolicy):
                row["online_fit_residual_mae_K"] = (
                    engine.prediction_error_sum / max(1, engine.prediction_samples)
                )
                row["estimated_delivered_abs_kw_sum"] = engine.actual_thermal_sum
                row["planned_abs_kw_sum"] = engine.expected_thermal_sum
            return row, comparison
        finally:
            pilot.TeamHVACResearchPolicy = original

    rb.numeric_source_pin, pilot.run_arm = pinned, run
    try:
        pilot.main()
    finally:
        rb.numeric_source_pin, pilot.run_arm = source_pin, run_arm
        pilot.PLANS.clear()
        pilot.PLANS.update(original_plans)


if __name__ == "__main__":
    main()
