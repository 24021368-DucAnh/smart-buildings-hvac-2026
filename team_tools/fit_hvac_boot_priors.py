"""Reproduce pooled and leave-building-out HVAC starting coefficients."""

import argparse
import json
from pathlib import Path

import numpy as np

from team_tools.audit_hvac_geometry import screen


DEVELOPMENT = (
    "building_train_1__fairbanks_1",
    "building_train_2__denver_8",
    "building_train_4__phoenix_8",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source, rows = [], []
    for name in DEVELOPMENT:
        info, samples = screen(args.corpus / "episodes" / name, Path("smart_buildings/training_scenarios"))
        if info["split"] != "train" or not samples:
            raise ValueError(f"Expected train-only passive response samples for {name}")
        source.append(info)
        rows.extend(samples)
    profiles = {}
    for target in ("pooled", *(r["case"] for r in source)):
        train = [r for r in rows if r["case"] != target]
        exposure = np.array([r["exposure"] for r in train])
        leakage = np.array([r["leak"] for r in train])
        centered = exposure - exposure.mean()
        slope = max(0., float(np.dot(centered, leakage - leakage.mean()) /
                              np.dot(centered, centered)))
        profiles[target] = dict(median=float(np.median(leakage)),
                                intercept=max(0., float(np.mean(leakage - slope * exposure))),
                                slope=slope, zones=len(train))
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(dict(profiles=profiles, sources=source), file, indent=2)


if __name__ == "__main__":
    main()
