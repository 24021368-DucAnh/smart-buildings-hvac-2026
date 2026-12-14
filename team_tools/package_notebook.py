"""Build and verify the standalone Kaggle submission notebook for R38."""

import argparse
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = ROOT / "notebook" / "Team3_R38_HourlyHeat.ipynb"

SOURCES = (
    ("upstream", "team/hvac/nmindui_original.py", ()),
    ("dispatch", "team/hvac/dispatch.py", ("from .nmindui_original import HeatBalanceDispatchPolicy",)),
    ("heat-forecast", "team/hvac/heat_forecast.py", ("from .dispatch import AdaptiveDispatchPolicy",)),
)

BOOTSTRAP_CELL = """import os
import sys
from pathlib import Path

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ[key] = "1"

candidates = [
    Path("/kaggle/input/competitions/neurips-2026-smart-buildings"),
    Path("/kaggle/input/neurips-2026-smart-buildings"),
]
DATA_ROOT = next((path for path in candidates if (path / "smart_buildings").exists()), None)
if DATA_ROOT is None:
    raise FileNotFoundError("Attach the Smart Buildings competition data")

sys.path.insert(0, str(DATA_ROOT))
sys.path.insert(0, str(DATA_ROOT / "kaggle_evaluation"))
"""

SERVER_CELL = """from kaggle_evaluation import smart_buildings_inference_server


class SubmissionPolicy(HourlyHeatPolicy, smart_buildings_inference_server.Policy):
    pass


smart_buildings_inference_server.SmartBuildingsInferenceServer(SubmissionPolicy).run(
    competition_data_folder=str(DATA_ROOT)
)
"""

KAGGLE_METADATA = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python"},
    "kaggle": {
        "isInternetEnabled": False,
        "isGpuEnabled": False,
        "language": "python",
        "sourceType": "notebook",
        "dataSources": [{"sourceType": "competition", "sourceId": 157303}],
        "accelerator": "none",
    },
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _serialize(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _code_cell(cell_id: str, text: str) -> dict:
    return {
        "id": cell_id,
        "cell_type": "code",
        "metadata": {},
        "outputs": [],
        "execution_count": None,
        "source": text.splitlines(keepends=True),
    }


def _markdown_cell(cell_id: str, text: str) -> dict:
    return {
        "id": cell_id,
        "cell_type": "markdown",
        "metadata": {},
        "source": text.splitlines(keepends=True),
    }


def build_notebook(root: Path = ROOT) -> tuple[dict, bytes]:
    """Assemble the standalone R38 notebook directly from team/hvac sources."""
    code_cells = [_code_cell("bootstrap", BOOTSTRAP_CELL)]
    source_specs = []

    for cell_id, rel_path, strip_imports in SOURCES:
        raw = (root / rel_path).read_bytes()
        lines = raw.decode("utf-8").splitlines(keepends=True)
        for statement in strip_imports:
            target = statement + "\n"
            if lines.count(target) != 1:
                raise ValueError(f"Expected single import {statement!r} in {rel_path}")
            lines.remove(target)
        embedded = "".join(lines)
        source_specs.append({
            "cell_id": cell_id,
            "path": rel_path,
            "removed_imports": list(strip_imports),
            "original_sha256": sha256(raw),
            "embedded_sha256": sha256(embedded.encode("utf-8")),
        })
        code_cells.append(_code_cell(cell_id, embedded))

    code_cells.append(_code_cell("official-server", SERVER_CELL))
    code_texts = ["".join(cell["source"]) for cell in code_cells]
    for cell, text in zip(code_cells, code_texts, strict=True):
        ast.parse(text, filename=cell["id"])
    control_sha = sha256(_serialize(code_texts))

    intro = (
        "# Team 3 — R38 Hourly Heat Forecast (INT3405E)\n\n"
        "Three-layer adaptive HVAC controller (CPU only, Internet off, resets per episode):\n\n"
        "1. **Learning:** Online zone heat-balance observer (`nmindui V2`, Apache-2.0) + "
        "online recursive Ridge forecasting the next-hour heating zone share (12-step delayed labels).\n"
        "2. **Uncertainty Estimation:** One-step innovation noise drives adaptive comfort margins "
        "(CtrlX `earned_margin`, Apache-2.0) and nominal/adverse morning load scenarios.\n"
        "3. **Decision Making:** Morning Scenario MPC (`R26C`), flow-preserving pressure trim (`R04`), "
        "and a 5-minute closing-step guard enabled after two consecutive Ridge forecasts exceed 0.5.\n\n"
        f"Ordered code SHA-256: `{control_sha}`.\n"
    )
    license_text = (root / "LICENSE").read_text(encoding="utf-8").rstrip("\n")
    license_md = f"## License\n\n```text\n{license_text}\n```\n"

    manifest = {
        "milestone": "R38",
        "selected_policy": "HourlyHeatPolicy",
        "notebook": NOTEBOOK_PATH.name,
        "sources": source_specs,
        "control_sha256": control_sha,
    }
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {**KAGGLE_METADATA, "team3": manifest},
        "cells": [
            _markdown_cell("intro", intro),
            *code_cells,
            _markdown_cell("license", license_md),
        ],
    }
    return manifest, _serialize(notebook)


def verify_notebook(path: Path = NOTEBOOK_PATH, root: Path = ROOT) -> tuple[dict, str]:
    manifest, payload = build_notebook(root)
    if path.read_bytes() != payload:
        raise ValueError(f"{path.name} does not match team/hvac sources; run with --write")
    return manifest, sha256(payload)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="rebuild notebook/Team3_R38_HourlyHeat.ipynb")
    parser.add_argument("--output", type=Path, help="export a verified copy into a new directory")
    args = parser.parse_args(argv)

    manifest, payload = build_notebook()
    if args.write:
        NOTEBOOK_PATH.parent.mkdir(parents=True, exist_ok=True)
        NOTEBOOK_PATH.write_bytes(payload)
    else:
        verify_notebook()

    if args.output is not None:
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output / NOTEBOOK_PATH.name).write_bytes(payload)

    print(NOTEBOOK_PATH.name, sha256(payload), f"(control: {manifest['control_sha256'][:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
