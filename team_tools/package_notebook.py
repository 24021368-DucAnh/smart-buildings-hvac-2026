"""Verify and export the standalone Kaggle submission notebook for R38."""

import argparse
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_PATH = ROOT / "notebook" / "Team3_R38_HourlyHeat.ipynb"
UPSTREAM_PATH = "team/hvac/nmindui_original.py"

EXPECTED_CODE_IDS = (
    "bootstrap",
    "upstream",
    "dispatch",
    "heat-forecast",
    "official-server",
)

EXPECTED_SYMBOLS = {
    "upstream": {"HeatBalanceDispatchPolicy"},
    "dispatch": {"trim_pressure", "AdaptiveDispatchPolicy"},
    "heat-forecast": {"HeatForecaster", "HourlyHeatPolicy"},
    "official-server": {"SubmissionPolicy"},
}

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


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _serialize(obj) -> bytes:
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _top_level_names(tree: ast.Module) -> set[str]:
    return {
        node.name
        for node in tree.body
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
    }


def verify_notebook(path: Path = NOTEBOOK_PATH, root: Path = ROOT) -> tuple[dict, str]:
    """Verify the shipped R38 submission notebook structure, metadata, and upstream integrity."""
    raw = path.read_bytes()
    nb = json.loads(raw)
    if nb.get("nbformat") != 4:
        raise ValueError(f"Expected nbformat 4 in {path.name}")

    kaggle = nb.get("metadata", {}).get("kaggle", {})
    if kaggle.get("isInternetEnabled") is not False or kaggle.get("isGpuEnabled") is not False:
        raise ValueError("Kaggle metadata must disable Internet and GPU")
    if not any(
        ds.get("sourceType") == "competition" and ds.get("sourceId") == 157303
        for ds in kaggle.get("dataSources", [])
    ):
        raise ValueError("Kaggle metadata must attach competition sourceId 157303")

    code_cells = [cell for cell in nb.get("cells", []) if cell.get("cell_type") == "code"]
    ids = tuple(cell.get("id") for cell in code_cells)
    if ids != EXPECTED_CODE_IDS:
        raise ValueError(f"Expected code cell ids {EXPECTED_CODE_IDS}, got {ids}")

    code_texts = ["".join(cell.get("source", [])) for cell in code_cells]
    by_id = dict(zip(ids, code_texts, strict=True))

    if by_id["bootstrap"] != BOOTSTRAP_CELL:
        raise ValueError("Bootstrap cell does not match expected Kaggle setup")
    if by_id["official-server"] != SERVER_CELL:
        raise ValueError("Official server cell does not match expected Kaggle entrypoint")

    upstream_raw = (root / UPSTREAM_PATH).read_bytes()
    if by_id["upstream"].encode("utf-8") != upstream_raw:
        raise ValueError(f"Upstream cell does not match {UPSTREAM_PATH} verbatim")

    for cell_id, text in by_id.items():
        tree = ast.parse(text, filename=cell_id)
        required = EXPECTED_SYMBOLS.get(cell_id, set())
        missing = required - _top_level_names(tree)
        if missing:
            raise ValueError(f"Cell {cell_id!r} missing expected definitions: {sorted(missing)}")

    control_sha = sha256(_serialize(code_texts))
    manifest = {
        "milestone": "R38",
        "selected_policy": "HourlyHeatPolicy",
        "notebook": path.name,
        "upstream_path": UPSTREAM_PATH,
        "upstream_sha256": sha256(upstream_raw),
        "control_sha256": control_sha,
        "code_line_counts": {cell_id: len(text.splitlines()) for cell_id, text in by_id.items()},
    }
    return manifest, sha256(raw)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="export a verified copy into a new directory")
    args = parser.parse_args(argv)

    manifest, file_sha = verify_notebook()
    if args.output is not None:
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output / NOTEBOOK_PATH.name).write_bytes(NOTEBOOK_PATH.read_bytes())

    print(NOTEBOOK_PATH.name, file_sha, f"(control: {manifest['control_sha256'][:12]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
