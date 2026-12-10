"""Build the CPU-only R04/R06 Kaggle research notebook and frozen payload."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from team_tools import build_kaggle_r04_cpu as r04
from team_tools.run_nmindui_r06 import GATE_KEYS


ROOT = r04.ROOT
DEFAULT_OUTPUT = ROOT / "artifacts" / "kaggle-r06-cpu-20261210-01"
SOURCE_NAME = "r06-source.zip.bin"
NOTEBOOK_NAME = "kaggle-r06-cpu.ipynb"
DELIVERY_NAME = "kaggle-r06-cpu-delivery.zip"
GUIDE = ROOT / "team" / "R06_KAGGLE_GUIDE.md"
RUNNER_MODULE = "team_tools.run_nmindui_r06"
POLICIES = ("team3_flow_pressure_r04", "team3_component_guard_r06")
R06_SOURCES = (
    "team_tools/run_nmindui_r06.py",
    "team_tools/run_nmindui_r05.py",
    "team/evaluate_nmindui_r05.py",
    f"{r04.RESEARCH_DIR}/rank_trim.py",
    "team/evaluate_nmindui_r06.py",
    f"{r04.RESEARCH_DIR}/guarded_rank.py",
)

README = """# R04 và R06 trên Kaggle CPU

**NOT RUN trên Kaggle.** Notebook chạy R04 và R06 trên 5 kịch bản DEV-SMALL,
8.640 bước mỗi lượt. Trần là 1.800 giây mỗi lượt và 14.400 giây cho benchmark.

Chọn **Accelerator → None** và bật **Internet** để cài các phiên bản dependency
đã khóa trong môi trường Python 3.12. Gắn Dataset **Private** chứa đúng file
**r06-source.zip.bin** đi cùng notebook. Chạy tất cả các ô với **full**.

Tải **r06-summary.json** và **r06-results.zip** từ ô chạy hoặc mục **Output**.
Các tệp ghi bằng chứng DEV-SMALL cho R04/R06 và quyết định của driver. Việc chấm
điểm leaderboard dùng notebook nộp riêng và thao tác thủ công của nhóm.
"""


def require_clean_source(repo):
    changed = r04.git(
        repo, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all",
        "--", *r04.SOURCE_PATHS, *R06_SOURCES,
    )
    if changed:
        changed_names = ", ".join(entry[3:] for entry in changed.split("\0") if entry)
        raise ValueError(f"Packaging requires clean numerical source paths: {changed_names}")


def inspect_archive(path):
    policy_hashes = r04.inspect_archive(path)
    with ZipFile(path) as archive:
        source_hashes = {}
        for name in R06_SOURCES:
            source = archive.read(name)
            if not source:
                raise ValueError(f"Empty R06 source: {name}")
            source_hashes[name] = hashlib.sha256(source).hexdigest()
            if name.endswith(("rank_trim.py", "guarded_rank.py")):
                policy_hashes[name] = source_hashes[name]
    return policy_hashes, source_hashes


def _render(template, replacements):
    """Apply named template changes and fail if the inherited notebook drifts."""
    for before, after, expected_count in replacements:
        if template.count(before) != expected_count:
            raise ValueError(f"Unexpected R04 research template text: {before!r}")
        template = template.replace(before, after)
    return template


def make_notebook(manifest):
    explanation = README + (
        f"\nFrozen source {manifest['source_sha']}. "
        "R06 only changes the R04 ON plan when all guarded proxy components "
        "are no worse at the same state. This is not a guarantee on actual return. "
        "R01 inherits nmindui; R04 develops the teammate pressure-trim idea. "
        "Codex assisted R06 implementation and packaging; human hours unknown.\n"
    )
    helpers = _render(r04.HELPERS, (
        ("kaggle-r04-snapshot", "kaggle-r06-snapshot", 1),
        ("kaggle-r04@example.invalid", "kaggle-r06@example.invalid", 1),
        ('".r04-work"', '".r06-work"', 1),
        ('"r04-python"', '"r06-python"', 1),
        ('"team_tools.run_nmindui_pressure"', f'"{RUNNER_MODULE}"', 1),
        ("r04-summary.json", "r06-summary.json", 2),
        ("r04-results.zip", "r06-results.zip", 1),
        (
            "        and isinstance(gates, dict)\n",
            "        and isinstance(gates, dict)\n"
            f"        and set(gates) == set({tuple(sorted(GATE_KEYS))!r})\n"
            "        and all(type(value) is bool for value in gates.values())\n"
            '        and report.get("status") == ("ELIGIBLE_FOR_REVIEW" if all(gates.values()) else "KEEP_R04")\n',
            1,
        ),
    ))
    run = _render(r04.RUN, (
        ('"r04-" + uuid4().hex[:12]', '"r06-" + uuid4().hex[:12]', 1),
        ('("r04-summary.json", "r04-results.zip")', '("r06-summary.json", "r06-results.zip")', 1),
    ))
    results = _render(r04.RESULTS, (
        ('"r04-summary.json"', '"r06-summary.json"', 1),
        ("Loss R01 | Loss R04", "Loss R04 | Loss R06", 1),
        ("R04 − R01", "R06 − R04", 2),
        ("Mean loss R01 = {means[POLICIES[0]]:.8f} | R04 =",
         "Mean loss R04 = {means[POLICIES[0]]:.8f} | R06 =", 1),
    ))
    embedded = (
        f"SOURCE_MANIFEST = {manifest!r}\nROSTER = {r04.ROSTER!r}\nPOLICIES = {POLICIES!r}\n"
        + helpers
    )
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
            "kaggle": {
                "accelerator": "none", "dataSources": [], "isInternetEnabled": True,
                "language": "python", "sourceType": "notebook", "isGpuEnabled": False,
            },
            "project_provenance": manifest.copy(),
        },
        "cells": [
            r04.cell("markdown", "readme", explanation),
            r04.cell("code", "settings", r04.SETTINGS),
            r04.cell("code", "helpers", embedded),
            r04.cell("code", "run", run),
            r04.cell("code", "results", results),
        ],
    }


def build(output):
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    require_clean_source(ROOT)
    source_sha = r04.git(ROOT, "rev-parse", "HEAD").strip()
    output.mkdir(parents=True, exist_ok=False)
    source = output / SOURCE_NAME
    r04.git(
        ROOT, "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive",
        "--format=zip", f"--output={source.resolve()}", source_sha,
    )
    policy_hashes, source_hashes = inspect_archive(source)
    manifest = {
        "status": "NOT_RUN_ON_KAGGLE",
        "source_sha": source_sha,
        "source_zip": SOURCE_NAME,
        "source_zip_sha256": r04.sha256(source),
        "builder_sha256": r04.sha256(Path(__file__)),
        "inherited_builder_sha256": r04.sha256(Path(r04.__file__)),
        "notebook": NOTEBOOK_NAME,
        "runner_module": RUNNER_MODULE,
        "policy_source_sha256": policy_hashes,
        "r06_source_sha256": source_hashes,
        "attribution": {
            "source_repository": "https://github.com/24021368-DucAnh/smart-buildings-hvac-2026",
            "starter_kit": {
                "url": "https://github.com/smart-buildings-2026/starter-kit",
                "revision": "1fb75606d12e016463fbc63de704967c5b2bf9d5",
                "license": "Apache-2.0",
            },
            "nmindui_url": "https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497",
            "R01": "nmindui controller inherited with the Team 3 reset wrapper",
            "R04": "Teammate pressure trim adapted by Team 3 to preserve flow at all zones",
            "R06": "Componentwise post-trim proxy dominance relative to the R04 winner; no safety guarantee",
            "AI_assistance": "Codex assisted implementation, verification tooling, packaging, tests and guide",
            "human_hours": None,
        },
        "protocol": {
            "suite": "dev_small", "scenarios": r04.ROSTER, "policies": POLICIES,
            "full_steps_per_arm": 8640, "preflight_steps_per_arm": 288, "workers": 1,
            "threads": 1, "retries": 0, "timeout_seconds": 1800, "max_wall_seconds": 14400,
        },
    }
    notebook = output / NOTEBOOK_NAME
    r04.write_json(notebook, make_notebook(manifest))
    manifest["notebook_sha256"] = r04.sha256(notebook)
    r04.write_json(output / "manifest.json", manifest)
    (output / GUIDE.name).write_bytes(GUIDE.read_bytes())
    with ZipFile(output / DELIVERY_NAME, "x") as delivery:
        for name in (SOURCE_NAME, NOTEBOOK_NAME, "manifest.json", GUIDE.name):
            delivery.write(output / name, name)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    manifest = build(args.output)
    print(json.dumps({
        "output": str(args.output), "source_sha": manifest["source_sha"],
        "source_zip_sha256": manifest["source_zip_sha256"], "status": manifest["status"],
    }, indent=2))


if __name__ == "__main__":
    main()
