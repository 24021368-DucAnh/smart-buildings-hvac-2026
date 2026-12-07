"""Replay A's pinned source on saved DEV observations, without a simulator."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import time

import numpy as np

from smart_buildings.baselines.pid_plus import PIDWaterResetPolicy
from smart_buildings.evaluate import create_building_meta_data, load_hybrid_environment
from team_tools.build_kaggle_trial import checkpoint_engine, policy_sources
from team_tools.dataset import digest


A_SHA = "67e550c46e9208883f4d2ccb65b4d8cfda134b0e"
CASES = ("building_train_1__fairbanks_1", "building_train_4__phoenix_8")
KEYS = ("continuous_action", "discrete_action")
SCENARIOS = Path("smart_buildings/training_scenarios")


def same_action(left, right):
    return all(
        left[k].dtype == right[k].dtype and left[k].shape == right[k].shape
        and left[k].tobytes() == right[k].tobytes()
        for k in KEYS
    )


def audit_episode(engine, folder):
    metadata, arrays = (folder / name for name in ("metadata.json", "arrays.npz"))
    pins = {path.name: digest(path) for path in (metadata, arrays)}
    stored_meta = json.loads(metadata.read_bytes())
    scenario = SCENARIOS / folder.name.replace("__", "/")
    env = load_hybrid_environment(scenario / "config.gin")
    try:
        meta = create_building_meta_data(env, scenario)
        spec = env.action_spec()
    finally:
        env.close()
    assert meta["observation_field_names"] == stored_meta["observation_fields"]
    with np.load(arrays, allow_pickle=False) as saved:
        observations = saved["observations"][288:576].copy()
    assert len(observations) == 288
    assert np.isfinite(observations).all()
    observations.flags.writeable = False
    source_obs = sha256(observations.tobytes()).hexdigest()

    base = PIDWaterResetPolicy(meta, spec)
    off = engine(meta, spec, enable_a=False)
    on = engine(meta, spec)
    fresh = engine(meta, spec)
    controller = engine(meta, spec).zone_controller
    vav_indices = {i for _, _, d, r, _, _ in controller.zones for i in (d, r)
                   if i is not None}
    non_vav = sorted(set(range(meta["n_continuous_action"])) - vav_indices)
    updated = ahu_on = ahu_off = 0
    for obs in observations:
        expected = base.get_action(obs)
        assert same_action(off.get_action(obs), expected)
        for value in expected.values():
            value.flags.writeable = False
        snapshot = {key: value.tobytes() for key, value in expected.items()}
        result = controller.adjust(obs, expected)
        assert all(expected[key].tobytes() == snapshot[key] for key in expected)
        assert not any(np.shares_memory(result[k], expected[k]) for k in KEYS)
        assert result["discrete_action"].tobytes() == snapshot["discrete_action"]
        assert (result["continuous_action"][non_vav].tobytes()
                == expected["continuous_action"][non_vav].tobytes())
        assert np.isfinite(result["continuous_action"]).all()
        assert (np.abs(result["continuous_action"]) <= 1).all()
        assert same_action(controller.adjust(obs, expected, {"enable_a": False}), expected)
        updated += not same_action(result, expected)
        states = controller.last_ahu_states.values()
        ahu_on += sum(s["ahu_on"] for s in states)
        ahu_off += sum(not s["ahu_on"] for s in states)
        on.get_action(obs)
    assert updated and ahu_on and ahu_off
    controller = on.zone_controller
    assert any(controller.zone_integrals.values()), "episode did not exercise zone state"
    on.reset()
    assert not any(controller.zone_integrals.values())
    assert all(t is None for t in controller.zone_prev_temps.values())
    assert controller.last_ahu_states == {} and controller.last_water_temp is None
    for obs in observations:
        assert same_action(on.get_action(obs), fresh.get_action(obs))
    assert sha256(observations.tobytes()).hexdigest() == source_obs
    assert pins == {path.name: digest(path) for path in (metadata, arrays)}
    return dict(case=folder.name, steps=len(observations), changed_vav_steps=updated,
                ahu_on=ahu_on, ahu_off=ahu_off, input_sha256=pins)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    wall, cpu = time.perf_counter(), time.process_time()
    _, source = policy_sources("candidate_a", A_SHA)
    engine = checkpoint_engine(A_SHA)
    rows = [audit_episode(engine, args.corpus / "episodes" / case) for case in CASES]
    report = dict(status="VERIFIED_OFFLINE_REPLAY", a_sha=A_SHA, source=source, rows=rows,
                  wall_s=time.perf_counter() - wall, cpu_s=time.process_time() - cpu)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(report, output, indent=2)
    print(json.dumps(report["rows"], indent=2))


if __name__ == "__main__":
    main()
