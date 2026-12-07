"""Check causal thermal predictions with the B03 actions already on disk."""

import argparse
import json
from pathlib import Path
from time import perf_counter, process_time

import numpy as np

from team_tools.dataset import digest
from team_tools.hvac_thermal_dispatch import AIR_CAPACITY, MAX_DISCHARGE_K
from team_tools.hvac_zone_response import ZoneResponse


def estimate_heat(meta, obs, cont, disc, *, use_readback=False):
    sensors = {name: i for i, name in enumerate(meta["observation_fields"])}
    commands = {name: i for i, name in enumerate(meta["continuous_fields"])}
    switches = {name: i for i, name in enumerate(meta["discrete_fields"])}
    temp = obs[:, meta["zone_indices"]]
    outside = np.empty_like(temp)
    heat = np.empty_like(temp[:-1])
    groups = {}
    for j, zone in enumerate(meta["zone_ids"]):
        groups.setdefault(meta["zone_to_ahu"][zone], []).append((j, zone))
    water = obs[:-1, sensors["hws_supply_water_temperature_sensor"]]
    pump = disc[:, switches["hws_supervisor_run_command"]]
    pressure = cont[:, commands["hws_differential_pressure_setpoint"]]
    for ahu, mapped in groups.items():
        ids, zones = zip(*mapped)
        prefix = "ahs_" + ahu
        oat = obs[:, sensors[prefix + "_outside_air_temperature_sensor"]]
        outside[:, ids] = oat[:, None]
        mix = np.clip(cont[:, commands[prefix + "_recirculation_percentage_command"]], 0, .7)
        supply = np.minimum(
            mix * temp[:-1, ids].mean(axis=1) + (1 - mix) * oat[:-1],
            cont[:, commands[prefix + "_supply_air_temperature_setpoint"]],
        )[:, None]
        run = disc[:, switches[prefix + "_supervisor_run_command"]]
        dx = cont[:, commands[prefix + "_supply_air_static_pressure_setpoint"]]
        p = np.where(run, np.maximum(200, dx), 0)
        rated = obs[:-1, [sensors[z + "_supply_air_flowrate_setpoint"] for z in zones]]
        damper = cont[:, [commands[z + "_supply_air_damper_percentage_command"] for z in zones]]
        valve = cont[:, [commands[z + "_reheat_valve_percentage_command"] for z in zones]]
        flow = rated * np.clip(damper, .1, 1) * np.sqrt(p / 2000)[:, None]
        if use_readback:
            measured = obs[1:, sensors[prefix + "_supply_air_flowrate_sensor"]]
            allocated = flow.sum(axis=1)
            scale = np.divide(measured, allocated, out=np.zeros_like(measured), where=allocated > 0)
            flow *= scale[:, None]
        coil = (.56 * (pump * np.sqrt(np.maximum(0, pressure) / 20))[:, None]
                * np.clip(valve, 0, 1) * np.maximum(water[:, None] - supply, 0))
        lift = np.minimum(coil, AIR_CAPACITY * flow * np.maximum(MAX_DISCHARGE_K - supply, 0))
        heat[:, ids] = AIR_CAPACITY * flow * (supply - temp[:-1, ids]) + lift
    return temp, outside, heat


def screen(folder):
    metadata, data = (folder / name for name in ("metadata.json", "arrays.npz"))
    meta = json.loads(metadata.read_bytes())
    with np.load(data, allow_pickle=False) as saved:
        temp, outside, heat = estimate_heat(meta, saved["observations_native"],
                                           saved["continuous_action_native"],
                                           saved["discrete_action"])
    if not all(np.isfinite(x).all() for x in (temp, outside, heat)):
        raise ValueError("Nonfinite B03 input")
    reports = {}
    for lag in (0, 1):
        model = ZoneResponse(temp.shape[1])
        for t in range(1, len(heat) - 2):
            model.update(temp[t])
            q = heat[t - lag]
            pred = (model.coefficients[:, 0] * (outside[t] - temp[t])
                    + model.coefficients[:, 1] * q)
            if t == 1:
                metrics = np.zeros((2, 2))
                samples = 0
            if t >= 288:
                target = temp[t + 1] - temp[t], temp[t + 3] - temp[t]
                metrics += [[np.abs(target[0] - pred).sum(), np.abs(target[0]).sum()],
                            [np.abs(target[1] - 3 * pred).sum(), np.abs(target[1]).sum()]]
                samples += len(q)
            model.remember(temp[t], outside[t], q)
        reports[str(lag)] = dict(
            mae_K=(metrics / samples).tolist(), samples=samples,
            controlled_zones=int((model.control_samples >= 12).sum()),
        )
    return dict(scenario=meta["scenario"], split=meta["split"], input_sha256=digest(data),
                metadata_sha256=digest(metadata), lags=reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    wall, cpu = perf_counter(), process_time()
    rows = []
    for folder in sorted((args.corpus / "episodes").iterdir()):
        if not folder.name.startswith("building_train_"):
            continue
        row = screen(folder)
        rows.append(row)
        print(json.dumps(row), flush=True)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(dict(status="CAUSAL_OFFLINE_PREDICTIONS", order="horizon 1/3 × model/persistence",
                       rows=rows, wall_s=perf_counter()-wall, cpu_s=process_time()-cpu), out, indent=2)


if __name__ == "__main__":
    main()
