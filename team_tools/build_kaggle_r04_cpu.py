"""Build the CPU-only R01/R04 Kaggle research notebook and frozen source payload.

AI-assisted packaging of the existing benchmark. The builder runs no evaluator.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "artifacts" / "kaggle-r04-cpu-20261210-02"
SOURCE_NAME = "r04-source.zip.bin"
NOTEBOOK_NAME = "kaggle-r04-cpu.ipynb"
GUIDE = ROOT / "team" / "KAGGLE_R04_CPU_GUIDE.md"
RESEARCH_DIR = "team/research/nmindui_20261209"
ORIGINAL_POLICY = f"{RESEARCH_DIR}/nmindui_original.py"
ORIGINAL_POLICY_SHA256 = "43c20dde6ed3a8d9c8afa4736e16a4dbc4e7ec39b43496e60ff9ef0189b33f0b"
ROSTER = (
    "building_train_1/fairbanks_1",
    "building_train_2/denver_8",
    "building_train_4/phoenix_8",
    "building_train_5/atlanta_6",
    "building_train_7/singapore_6",
)
POLICIES = ("team3_heat_balance_r01", "team3_flow_pressure_r04")
SOURCE_PATHS = (
    "smart_buildings", "team/policy", f":(glob){RESEARCH_DIR}/**/*.py",
    "team/__init__.py", "team/research/__init__.py", "team/evaluate_a.py",
    "team/evaluate_nmindui.py", "team_tools/__init__.py",
    "team_tools/run_nmindui_pressure.py", "team_tools/run_batch.py",
    "team_tools/benchmark.py", "team_tools/dataset.py", "team_tools/score_generated.py",
    "team_tools/assemble_benchmark.py", "score_leaderboard.py",
    "configs/benchmark_manifest.yaml", "pyproject.toml", "uv.lock",
)


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, encoding="utf-8")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def require_clean_source(repo):
    changed = git(
        repo, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all",
        "--", *SOURCE_PATHS,
    )
    if changed:
        changed_names = ", ".join(entry[3:] for entry in changed.split("\0") if entry)
        raise ValueError(f"Packaging requires clean numerical source paths: {changed_names}")


def inspect_archive(path):
    """Bind policy bytes and check the input files referenced by the fixed roster."""
    with ZipFile(path) as archive:
        names = archive.namelist()
        policy_hashes = {
            name: hashlib.sha256(archive.read(name)).hexdigest()
            for name in names if name.startswith(f"{RESEARCH_DIR}/") and name.endswith(".py")
        }
        if policy_hashes.get(ORIGINAL_POLICY) != ORIGINAL_POLICY_SHA256:
            raise ValueError("Archived nmindui source differs from the frozen upstream policy bytes")
        for name in ("LICENSE", "NOTICE", "team_tools/run_nmindui_pressure.py", "uv.lock", "pyproject.toml"):
            archive.getinfo(name)
        for scenario in ROSTER:
            folder = f"smart_buildings/training_scenarios/{scenario}"
            for asset in ("config.gin", "config.yaml", "floor_plan.npy", "zone_map.npy"):
                if archive.getinfo(f"{folder}/{asset}").file_size == 0:
                    raise ValueError(f"Empty source asset: {folder}/{asset}")
            config = archive.read(f"{folder}/config.gin").decode("utf-8")
            for macro in ("weather_csv_path", "floor_plan_filepath", "zone_map_filepath"):
                match = re.search(rf"(?m)^\s*{macro}\s*=\s*(['\"].*['\"])\s*(?:#.*)?$", config)
                if match is None:
                    raise ValueError(f"Missing {macro} in {folder}/config.gin")
                referenced = ast.literal_eval(match[1])
                if archive.getinfo(referenced).file_size == 0:
                    raise ValueError(f"Empty referenced source asset: {referenced}")
    return policy_hashes


README = """# R01 và R04 trên Kaggle CPU

**NOT RUN trên Kaggle.** Notebook nghiên cứu này chạy cặp R01/R04 trên 5 kịch bản DEV-SMALL, với 8.640 bước mỗi lượt. Trần là 1.800 giây cho từng lượt và 14.400 giây cho cả benchmark.

Bản 02 dùng uv để tạo môi trường Python 3.12 và cài pip, kể cả khi Python hệ thống thiếu ensurepip.

Nhập notebook vào Kaggle, chọn **Accelerator → None** và bật **Internet** để cài dependency theo phiên bản khóa. Tạo một Dataset **Private** chứa đúng file **r04-source.zip.bin**, rồi gắn Dataset bằng **Add Input**. Giữ nguyên tên và phần mở rộng của file. Chạy tất cả ô với chế độ mặc định **full**.

Đọc trạng thái và bảng ở cuối notebook. Tải **r04-summary.json** và **r04-results.zip** từ liên kết trong ô chạy hoặc từ **Output** của phiên bản đã lưu. Kết quả này dùng cho đánh giá nghiên cứu DEV-SMALL. Điểm leaderboard cần một lượt nộp riêng qua quy trình của đội.
"""

SETTINGS = """# Mặc định chạy đủ 10 lượt. Chỉ đổi thành "preflight" nếu muốn chạy kiểm tra 288 bước.
MODE = "full"
# None sinh tên mới mỗi lần chạy. Có thể điền tên ngắn duy nhất nếu cần ghi sổ riêng.
EXPERIMENT_PREFIX = None
"""

HELPERS = r'''
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import sys
from time import monotonic
import tomllib
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

THREAD_LIMITS = {
    name: "1"
    for name in (
        "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
        "NUMBA_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
    )
}


def child_env():
    env = os.environ.copy()
    for name in ("PYTHONHOME", "PYTHONPATH", "PYTHONOPTIMIZE", "GIT_DIR", "GIT_WORK_TREE",
                 "GIT_INDEX_FILE", "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS"):
        env.pop(name, None)
    return {
        **env, **THREAD_LIMITS, "PYTHONHASHSEED": "0", "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1", "CUDA_VISIBLE_DEVICES": "", "MPLBACKEND": "Agg",
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
    }


def discover_source(input_root, filename):
    matches = sorted(path for path in input_root.rglob(filename) if path.is_file())
    if len(matches) != 1:
        raise ValueError(f"Attach one private Dataset with exactly one {filename}; found {len(matches)}.")
    if not matches[0].resolve().is_relative_to(input_root.resolve()):
        raise ValueError("Source ZIP resolves outside the Kaggle Input mount")
    return matches[0]


def extract_source(source, repo):
    with ZipFile(source) as archive:
        seen = set()
        for member in archive.infolist():
            name = member.filename.rstrip("/")
            parts = name.split("/")
            mode = stat.S_IFMT(member.external_attr >> 16)
            expected_type = stat.S_IFDIR if member.is_dir() else stat.S_IFREG
            if (
                any(part in {"", ".", ".."} for part in parts)
                or re.search(r'[:\\<>|*?"]', name)
                or member.filename != member.orig_filename
                or name in seen
                or mode not in (0, expected_type)
                or any(part.casefold() == ".git" for part in PurePosixPath(name).parts)
            ):
                raise ValueError(f"Unsafe source ZIP entry: {member.orig_filename!r}")
            seen.add(name)
        repo.mkdir(exist_ok=False)
        archive.extractall(repo)


def prepare_source(input_root, repo, manifest):
    source = discover_source(input_root, manifest["source_zip"])
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != manifest["source_zip_sha256"]:
        raise ValueError("Source ZIP SHA-256 mismatch; attach the archive delivered with this notebook.")
    extract_source(source, repo)
    env = child_env()

    def git(*args):
        return subprocess.run(
            ["git", "-c", "core.autocrlf=false", "-c", "core.hooksPath=" + os.devnull, *args],
            cwd=repo, env=env, check=True, capture_output=True, text=True, encoding="utf-8",
        ).stdout.strip()

    git("init", "--quiet", "--initial-branch=kaggle-r04-snapshot")
    git("add", "--force", "--all")
    git(
        "-c", "user.name=Kaggle Research Snapshot", "-c", "user.email=kaggle-r04@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "--quiet",
        "-m", f"Kaggle packaging snapshot of source {manifest['source_sha']}",
    )
    snapshot = git("rev-parse", "HEAD")
    if snapshot == manifest["source_sha"] or git("status", "--porcelain"):
        raise ValueError("Expected a distinct, clean Kaggle source snapshot")
    return snapshot


def setup_environment(repo, venv, env, python_dir):
    uv = shutil.which("uv")
    if not uv:
        raise RuntimeError("This notebook needs the uv executable from the Kaggle CPU image.")
    uv_env = {
        **env, "UV_PYTHON_INSTALL_DIR": str(python_dir),
        "UV_CACHE_DIR": str(venv.parent / "uv-cache"),
    }
    version_probe = "import json, sys; print(json.dumps(list(sys.version_info[:2])))"
    kernel_version = json.loads(subprocess.run(
        [sys.executable, "-c", version_probe], env=env, check=True, capture_output=True, text=True,
    ).stdout)
    if kernel_version < [3, 12]:
        raise RuntimeError("Kaggle kernel must provide Python >=3.12 for this notebook.")
    python = sys.executable if kernel_version == [3, 12] else shutil.which("python3.12")
    if not python:
        subprocess.run([uv, "--no-config", "python", "install", "3.12", "--no-bin"],
                       cwd=venv.parent, env=uv_env, check=True)
        python = subprocess.run(
            [uv, "--no-config", "python", "find", "3.12", "--managed-python"],
            cwd=venv.parent, env=uv_env, check=True, capture_output=True, text=True,
        ).stdout.strip()
    subprocess.run(
        [uv, "--no-config", "venv", "--python", python, "--seed", str(venv)],
        cwd=venv.parent, env=uv_env, check=True,
    )
    engine = venv / "bin" / "python"
    pins = tomllib.loads((repo / "pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    subprocess.run(
        [str(engine), "-m", "pip", "--disable-pip-version-check", "install", "--no-cache-dir", *pins],
        cwd=repo, env=env, check=True,
    )
    runtime_probe = """
import json, platform, sys
from importlib.metadata import version
import numpy
import numba

pins = json.loads(sys.argv[1])
mismatched = [pin for pin in pins if version(pin.split('==', 1)[0]) != pin.split('==', 1)[1]]
if (sys.version_info[:2] != (3, 12)
        or numpy.__version__ != "2.0.2" or numba.__version__ != "0.60.0" or mismatched):
    raise RuntimeError("Invalid child runtime or dependency pins: " + str(mismatched))
print(json.dumps({
    "python": platform.python_version(), "platform": platform.platform(),
    "numpy": numpy.__version__, "numba": numba.__version__, "declared_pins": pins,
    "accelerator": "cpu", "threads": 1,
}))
"""
    try:
        runtime = json.loads(subprocess.run(
            [str(engine), "-c", runtime_probe, json.dumps(pins)], env=env,
            check=True, capture_output=True, text=True,
        ).stdout)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f"Child runtime verification failed:\n{error.stderr.strip()}") from error
    return engine, runtime


def load_evidence(stage, name):
    def reject_constant(value):
        raise ValueError(f"Nonfinite JSON value: {value}")

    try:
        data = json.loads((stage / name).read_text(encoding="utf-8"), parse_constant=reject_constant)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


def records(value):
    return value if isinstance(value, list) and all(isinstance(item, dict) for item in value) else []


def summarize(stage, manifest, snapshot, runtime, mode, steps, prefix, elapsed, phase, failure):
    driver = load_evidence(stage, "driver.json")
    report = load_evidence(stage, "report.json")
    index = load_evidence(stage, "index.json")
    attempts = records(index.get("attempts"))
    cases = records(report.get("rows"))
    roster = [(scenario, policy) for scenario in ROSTER for policy in POLICIES]
    full_jobs = [
        (f"{prefix}-{number:03}", scenario, policy)
        for number, (scenario, policy) in enumerate(roster, start=1)
    ]
    verified = {
        (item.get("id"), item.get("scenario"), item.get("policy"))
        for item in attempts if item.get("status") == "VERIFIED"
    }
    means = report.get("mean_loss")
    gates = report.get("gates")
    full = (
        mode == "full" and failure is None
        and driver.get("status") == report.get("driver_status") == "SUCCEEDED_FULL"
        and driver.get("steps") == report.get("steps") == steps == 8640
        and driver.get("source_sha") == report.get("source_sha") == snapshot
        and driver.get("workers") == 1 and driver.get("retries") == 0
        and [(item.get("id"), item.get("scenario"), item.get("policy"))
             for item in records(driver.get("jobs_expected"))] == full_jobs
        and len(attempts) == len(verified) == len(full_jobs) == 10
        and verified == set(full_jobs)
        and tuple(row.get("scenario") for row in cases) == ROSTER
        and all(isinstance(row.get(arm), dict) and finite(row[arm].get("loss"))
                for row in cases for arm in ("baseline", "candidate"))
        and all(finite(row.get("delta_loss")) for row in cases)
        and isinstance(means, dict) and set(means) == set(POLICIES)
        and all(finite(value) for value in means.values())
        and isinstance(gates, dict)
    )
    if full:
        status = "VERIFIED_FULL"
    elif isinstance(failure, KeyboardInterrupt) or driver.get("status") == "INTERRUPTED":
        status = "INTERRUPTED"
    elif phase == "setup":
        status = "FAILED_SETUP"
    elif failure is not None:
        status = driver.get("status")
        if not isinstance(status, str) or status == "RUNNING" or status.startswith("SUCCEEDED"):
            status = "FAILED_DRIVER"
    elif mode == "preflight" and driver.get("status") == "SUCCEEDED_SMOKE":
        status = "PREFLIGHT_ONLY"
    else:
        status = "FAILED_VALIDATION"
    return {
        "status": status, "failure": driver.get("failure") or (str(failure) if failure else None),
        "driver_status": driver.get("status"), "experiment_prefix": prefix, "mode": mode,
        "suite": "dev_small", "steps": steps, "verified_arms": len(verified),
        "attempts": [
            {key: item.get(key) for key in ("id", "scenario", "policy", "status", "timeout_seconds")}
            for item in attempts
        ],
        "cases": cases, "mean_loss": means if full else None,
        "relative_mean_loss_reduction": report.get("relative_mean_loss_reduction") if full else None,
        "gates": gates if full else None, "recommendation": report.get("status") if full else None,
        "activation_observed": report.get("activation_observed"),
        "contract_reset_precondition": report.get("contract_reset_precondition"),
        "runtime": {
            **runtime, "workers": 1, "retries": 0, "timeout_seconds": 1800,
            "max_wall_seconds": 14400, "elapsed_wall_s_including_setup": elapsed,
            "driver_wall_s": driver.get("runtime_wall_s"),
        },
        "source": manifest, "snapshot_sha": snapshot,
    }


def export_results(output, stage, summary, manifest):
    summary_path = output / "r04-summary.json"
    manifest_path = output / "source-manifest.json"
    for path, payload in ((summary_path, summary), (manifest_path, manifest)):
        with path.open("x", encoding="utf-8") as stream:
            json.dump(payload, stream, indent=2, allow_nan=False)
            stream.write("\n")
    with ZipFile(output / "r04-results.zip", "x", ZIP_DEFLATED) as archive:
        for path in (summary_path, manifest_path, output / "driver.stdout.log", output / "driver.stderr.log"):
            if path.is_file():
                archive.write(path, path.name)
        for path in sorted(stage.rglob("*")):
            if path.is_file() and not path.is_symlink():
                archive.write(path, "raw/" + path.relative_to(stage).as_posix())


def run_experiment(working, input_root, mode, prefix, manifest):
    if mode not in ("full", "preflight"):
        raise ValueError('MODE must be "full" or "preflight".')
    if not isinstance(prefix, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", prefix):
        raise ValueError("Use a fresh 1–48 character experiment name with letters, digits, underscores or hyphens.")
    steps = 8640 if mode == "full" else 288
    output = working / prefix
    output.mkdir(parents=True, exist_ok=False)
    workspace = working / ".r04-work" / prefix
    repo = workspace / "source"
    stage = repo / "artifacts" / "nmindui-pressure" / prefix
    started = monotonic()
    snapshot = None
    runtime = {}
    failure = None
    phase = "setup"
    ran_driver = False
    try:
        workspace.mkdir(parents=True, exist_ok=False)
        snapshot = prepare_source(input_root, repo, manifest)
        engine, runtime = setup_environment(repo, workspace / "venv", child_env(), working / "r04-python")
        phase = "driver"
        print(f"{prefix}: {mode}, {steps} steps per arm. Driver logs will be saved in {output}.", flush=True)
        with (
            (output / "driver.stdout.log").open("xb") as stdout,
            (output / "driver.stderr.log").open("xb") as stderr,
        ):
            ran_driver = True
            subprocess.run(
                [
                    str(engine), "-u", "-m", "team_tools.run_nmindui_pressure",
                    "--steps", str(steps), "--experiment-prefix", prefix,
                    "--timeout-seconds", "1800", "--max-wall-seconds", "14400",
                ],
                cwd=repo, env=child_env(), stdout=stdout, stderr=stderr, check=True,
            )
    except BaseException as error:
        failure = error
        raise
    finally:
        raw = stage if ran_driver else output / "no-driver-artifacts"
        summary = summarize(raw, manifest, snapshot, runtime, mode, steps, prefix,
                            monotonic() - started, phase, failure)
        export_results(output, raw, summary, manifest)
        print(f"{summary['status']} | {output / 'r04-summary.json'}", flush=True)
    if summary["status"] == "FAILED_VALIDATION":
        raise RuntimeError("Strict driver output did not contain ten verified full arms. See exported evidence.")
    return output
'''

RUN = """from IPython.display import FileLink, display

working = Path("/kaggle/working")
prefix = EXPERIMENT_PREFIX if EXPERIMENT_PREFIX is not None else "r04-" + uuid4().hex[:12]
output = None
try:
    output = run_experiment(working, Path("/kaggle/input"), MODE, prefix, SOURCE_MANIFEST)
finally:
    candidate = working / prefix if isinstance(prefix, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}", prefix) else None
    if candidate is not None:
        for name in ("r04-summary.json", "r04-results.zip"):
            path = candidate / name
            if path.is_file():
                display(FileLink(os.path.relpath(path)))
"""

RESULTS = """from IPython.display import Markdown, display

if output is None:
    print("Open the exported summary or results ZIP from the run cell.")
else:
    summary = json.loads((output / "r04-summary.json").read_text(encoding="utf-8"))
    print(summary["status"])
    if summary["status"] == "VERIFIED_FULL":
        lines = [
            "| Kịch bản | Loss R01 | Loss R04 | Δ loss (R04 − R01) |",
            "| --- | ---: | ---: | ---: |",
        ]
        for row in summary["cases"]:
            lines.append(
                f"| {row['scenario']} | {row['baseline']['loss']:.8f} | "
                f"{row['candidate']['loss']:.8f} | {row['delta_loss']:+.8f} |"
            )
        display(Markdown("\\n".join(lines)))
        means = summary["mean_loss"]
        print(f"Mean loss R01 = {means[POLICIES[0]]:.8f} | R04 = {means[POLICIES[1]]:.8f}")
        print("Driver recommendation:", summary["recommendation"])

        import matplotlib.pyplot as plt

        fig, axis = plt.subplots(figsize=(8, 3.8), layout="constrained")
        labels = [row["scenario"].split("/")[1] for row in summary["cases"]]
        deltas = [row["delta_loss"] for row in summary["cases"]]
        axis.barh(labels, deltas, color=["#177f74" if delta < 0 else "#ba5149" for delta in deltas])
        axis.axvline(0, color="#454545", linewidth=1)
        axis.set_xlabel("Δ loss (R04 − R01), thấp hơn tốt hơn")
        plt.show()
"""


def cell(kind, identifier, source):
    record = {"cell_type": kind, "id": identifier, "metadata": {}, "source": source.splitlines(True)}
    if kind == "code":
        record.update(execution_count=None, outputs=[])
    return record


def make_notebook(manifest):
    provenance = manifest["attribution"]
    explanation = README + (
        f"\nMã nguồn đã khóa tại commit {manifest['source_sha']}."
        "\nKaggle tạo một commit mới từ ZIP đã kiểm SHA-256 để driver có thể kiểm tra Git sạch."
        " Kết quả lưu cả SHA nguồn và SHA snapshot Kaggle."
        f"\n\nR01 kế thừa bộ điều khiển Apache-2.0 của nmindui ({provenance['nmindui_url']})."
        " R04 phát triển từ đề xuất pressure trim của thành viên nhóm, với ràng buộc giữ lưu lượng mọi zone."
        " Codex hỗ trợ triển khai, kiểm thử và đóng gói."
        f" [{provenance['official_name']}]({provenance['official_url']}).\n"
    )
    embedded = (
        f"SOURCE_MANIFEST = {manifest!r}\nROSTER = {ROSTER!r}\nPOLICIES = {POLICIES!r}\n" + HELPERS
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
            "project_provenance": manifest,
        },
        "cells": [
            cell("markdown", "readme", explanation), cell("code", "settings", SETTINGS),
            cell("code", "helpers", embedded), cell("code", "run", RUN), cell("code", "results", RESULTS),
        ],
    }


def write_json(path, payload):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def build(output):
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    require_clean_source(ROOT)
    source_sha = git(ROOT, "rev-parse", "HEAD").strip()
    output.mkdir(parents=True, exist_ok=False)
    source = output / SOURCE_NAME
    git(
        ROOT, "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive",
        "--format=zip", f"--output={source.resolve()}", source_sha,
    )
    manifest = {
        "status": "NOT_RUN_ON_KAGGLE",
        "source_sha": source_sha, "source_zip": SOURCE_NAME, "source_zip_sha256": sha256(source),
        "builder_sha256": sha256(Path(__file__)), "notebook": NOTEBOOK_NAME,
        "policy_source_sha256": inspect_archive(source),
        "attribution": {
            "source_repository": "https://github.com/24021368-DucAnh/smart-buildings-hvac-2026",
            "official_name": "Starter kit chính thức",
            "official_url": "https://github.com/smart-buildings-2026/starter-kit",
            "official_sha": "1fb75606d12e016463fbc63de704967c5b2bf9d5",
            "license": "Apache-2.0",
            "nmindui_url": "https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497",
            "R01": "nmindui controller inherited with Team 3 reset adaptation",
            "R04": "Teammate pressure trim idea adapted by Team 3 to preserve flow at all zones",
            "AI_assistance": "Codex assisted implementation, verification tooling, packaging, tests and guide",
            "human_hours": None,
        },
        "protocol": {
            "suite": "dev_small", "scenarios": ROSTER, "policies": POLICIES,
            "full_steps_per_arm": 8640, "preflight_steps_per_arm": 288, "workers": 1,
            "threads": 1, "retries": 0, "timeout_seconds": 1800, "max_wall_seconds": 14400,
        },
    }
    notebook = output / NOTEBOOK_NAME
    write_json(notebook, make_notebook(manifest))
    manifest["notebook_sha256"] = sha256(notebook)
    write_json(output / "manifest.json", manifest)
    (output / GUIDE.name).write_bytes(GUIDE.read_bytes())
    with ZipFile(output / "kaggle-r04-cpu-delivery.zip", "x") as delivery:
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

