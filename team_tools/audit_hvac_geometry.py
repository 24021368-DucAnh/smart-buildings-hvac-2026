"""Compare a floor-plan prior with a constant passive-leakage estimate."""

import argparse
import json
from pathlib import Path
from time import perf_counter, process_time

import numpy as np

from team_tools.dataset import digest
from team_tools.hvac_geometry_prior import exposure_by_room, leave_building_out


def screen(folder, scenarios):
    metadata, data = folder / "metadata.json", folder / "arrays.npz"
    meta = json.loads(metadata.read_bytes())
    case, split = meta["scenario"], meta["split"]
    floor, zone = (scenarios / case / name for name in ("floor_plan.npy", "zone_map.npy"))
    geometry = exposure_by_room(*(np.load(path, allow_pickle=False) for path in (floor, zone)))
    sensors = {name: i for i, name in enumerate(meta["observation_fields"])}
    switches = {name: i for i, name in enumerate(meta["discrete_fields"])}
    room = {vav: name for name, vav in meta["room_to_vav"].items()}
    with np.load(data, allow_pickle=False) as saved:
        raw = saved["observations"]
        native = saved["observations_native"]
        temps = saved["zone_temperature_K"]
        commands = saved["discrete_action"]
    # B03 stores raw occupancy counts in these collector episodes. Its native
    # convenience transform would apply a second normalization to this field.
    empty = raw[:-1, sensors["num_occupants"]] < .5
    pump_off = commands[:, switches["hws_supervisor_run_command"]] == 0
    samples = []
    for j, vav in enumerate(meta["zone_ids"]):
        label = room.get(vav)
        if label not in geometry:
            continue
        prefix = "ahs_" + meta["zone_to_ahu"][vav]
        air_off = commands[:, switches[prefix + "_supervisor_run_command"]] == 0
        dt = np.diff(temps[:, j])
        gap = native[:-1, sensors[prefix + "_outside_air_temperature_sensor"]] - temps[:-1, j]
        valid = air_off & np.r_[False, air_off[:-1]] & pump_off & empty & (gap < -6) & (abs(dt) < 4)
        if valid.sum() >= 200:
            cells, exposure = geometry[label]
            samples.append(dict(case=case, room=label, cells=cells, exposure=exposure,
                                leak=float(np.median(dt[valid] / gap[valid])),
                                steps=int(valid.sum())))
    source = {path.name: digest(path) for path in (metadata, data, floor, zone)}
    return dict(case=case, split=split, zones=len(samples), sha256=source), samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    wall, cpu = perf_counter(), process_time()
    sources, training = [], []
    for folder in sorted((args.corpus / "episodes").glob("building_train_*")):
        source, samples = screen(folder, Path("smart_buildings/training_scenarios"))
        sources.append(source)
        if source["split"] == "train":
            training.extend(samples)
    checks = leave_building_out(training)
    print(json.dumps(checks, indent=2))
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(dict(status="LEAVE_ONE_DEVELOPMENT_BUILDING_OUT", sources=sources,
                       checks=checks, wall_s=perf_counter()-wall, cpu_s=process_time()-cpu),
                  file, indent=2)


if __name__ == "__main__":
    main()
