"""Compare pre-update observations with delay-aware thermal forecasts on B03."""

import argparse
import json
from pathlib import Path
from time import perf_counter, process_time

import numpy as np

from team_tools.audit_adaptive_response import estimate_heat
from team_tools.dataset import digest
from team_tools.hvac_lag_response import LagResponse


def evaluate(folder):
    meta_path = folder / "metadata.json"
    data_path = folder / "arrays.npz"
    meta = json.loads(meta_path.read_bytes())
    with np.load(data_path, allow_pickle=False) as saved:
        obs = saved["observations_native"]
        cont = saved["continuous_action_native"]
        disc = saved["discrete_action"]
    temp, outside, forecast_heat = estimate_heat(meta, obs, cont, disc)
    _, _, observed_heat = estimate_heat(meta, obs, cont, disc, use_readback=True)
    if not all(np.isfinite(value).all() for value in (temp, outside, forecast_heat, observed_heat)):
        raise ValueError("Nonfinite B03 input")
    model = LagResponse(temp.shape[1])
    label = {"mae_model_1": 0., "mae_model_3": 0., "mae_persistence_1": 0.,
             "mae_persistence_3": 0.}
    samples = 0
    for t in range(1, len(forecast_heat) - 2):
        # Readback for issued action t-1 is first observable at t.
        model.update(temp[t], observed_heat[t - 1])
        if t >= 288:
            for horizon in (1, 3):
                projected, gain = model.projection(temp[t], outside[t], horizon=horizon)
                if horizon == 1:
                    # projection() floors inverse-control authority only.
                    gain = model.coefficients[:, 1]
                pred = projected + gain * forecast_heat[t]
                truth = temp[t + horizon]
                label[f"mae_model_{horizon}"] += float(np.abs(pred - truth).sum())
                label[f"mae_persistence_{horizon}"] += float(np.abs(temp[t] - truth).sum())
            samples += temp.shape[1]
        model.remember(temp[t], outside[t])
    return dict(case=meta["scenario"], split=meta["split"], samples=samples,
                metadata_sha256=digest(meta_path), arrays_sha256=digest(data_path),
                observed_heat_sum=float(np.abs(observed_heat).sum()),
                planned_heat_sum=float(np.abs(forecast_heat).sum()),
                **{k: value / samples for k, value in label.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    wall, cpu = perf_counter(), process_time()
    rows = []
    for folder in sorted((args.corpus / "episodes").glob("building_train_*")):
        row = evaluate(folder)
        rows.append(row)
        print(json.dumps(row), flush=True)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(dict(status="CAUSAL_OFFLINE_TWO_TAP", rows=rows,
                       wall_s=perf_counter()-wall, cpu_s=process_time()-cpu), output, indent=2)


if __name__ == "__main__":
    main()
