"""User-invoked unit checks with a source-bound receipt; never starts a benchmark."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = (
    "tests/test_r05_post_trim_ranking.py", "tests/test_nmindui_r05_runner.py",
    "tests/test_r05_packaging.py", "tests/test_r04_milestone_notebook.py",
)
OFFLINE = (
    "tests/test_audit_r04_results.py", "tests/test_audit_r05_results.py",
    "tests/test_report_r05_results.py", "tests/test_run_validation_checks.py",
)
SOURCE = (
    "team/research/nmindui_20261209/nmindui_original.py",
    "team/research/nmindui_20261209/policy.py",
    "team/research/nmindui_20261209/pressure_trim.py",
    "team/research/nmindui_20261209/rank_trim.py",
    "team/evaluate_nmindui.py", "team/evaluate_nmindui_r05.py",
    "team_tools/run_batch.py", "team_tools/benchmark.py",
    "team_tools/assemble_benchmark.py", "team_tools/run_nmindui_pressure.py",
    "team_tools/run_nmindui_r05.py", "team_tools/build_r04_milestone.py",
    "team_tools/build_kaggle_r04_cpu.py", "team_tools/build_kaggle_r05_cpu.py",
    "team_tools/audit_r04_results.py", "team_tools/audit_r05_results.py",
    "team_tools/report_r05_results.py", "team_tools/run_validation_checks.py",
    "configs/benchmark_manifest.yaml", "pyproject.toml", "uv.lock", "pytest.ini",
    "team/submission/Team3_ThermoShift_R01_20261209.ipynb",
    "tests/test_nmindui_pressure_trim.py",
)
THREAD_NAMES = (
    "OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
    "NUMBA_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pins(root, names):
    raw, canonical = {}, {}
    for name in names:
        content = (root / name).read_bytes()
        raw[name] = sha(content)
        canonical[name] = sha(content.replace(b"\r\n", b"\n"))
    return {"raw_sha256": raw, "canonical_lf_sha256": canonical}


def git_info(root):
    def read(*args):
        result = subprocess.run(["git", *args], cwd=root, capture_output=True,
                                text=True, encoding="utf-8", timeout=30, check=False)
        return result.stdout.strip() if result.returncode == 0 else None
    head, status = read("rev-parse", "HEAD"), read("status", "--porcelain")
    if head is None or len(head) != 40 or any(c not in "0123456789abcdef" for c in head) or status is None:
        raise ValueError("Git HEAD/status unavailable; cannot bind checks to a checkout")
    return {"head": head, "working_tree_dirty": bool(status)}


def source_names(root, tests):
    # Include shared fixtures, SDK/evaluator helpers, and added Python modules.
    extra = sorted(path.relative_to(root).as_posix()
                   for directory in ("smart_buildings", "team", "team_tools", "tests")
                   for path in (root / directory).rglob("*.py") if path.is_file())
    return tuple(dict.fromkeys((*SOURCE, *tests, *extra)))



def junit_counts(path):
    if path.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("JUnit report exceeds size limit")
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite") if root.tag == "testsuites" else []
    if len(suites) != 1:
        raise ValueError("Expected one pytest JUnit testsuite")
    counts = {key: int(suites[0].get(key, "-1")) for key in ("tests", "failures", "errors", "skipped")}
    if min(counts.values()) < 0 or sum(counts[key] for key in ("failures", "errors", "skipped")) > counts["tests"]:
        raise ValueError("Invalid JUnit counters")
    # Carry JUnit's counts as-is: plugins can count subtests differently from
    # pytest's terminal summary. Do not relabel this as a new project-test count.
    return counts


def run_checks(root, output, suite, timeout):
    tests = CANDIDATE if suite == "r05-candidate" else OFFLINE if suite == "r05-offline" else CANDIDATE + OFFLINE
    names = source_names(root, tests)
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    receipt = {
        "schema": "hvac-unit-check-receipt-v1", "status": "INCOMPLETE", "suite": suite,
        "started_at_utc": datetime.now(timezone.utc).isoformat(), "tests_selected": list(tests),
        "runtime": {"python": sys.version, "executable": sys.executable,
                    "packages": {}, "thread_limits": {key: "1" for key in THREAD_NAMES}},
        "timeout_seconds": timeout, "junit_counters": None, "exit_code": None,
        "source_before": None, "source_after": None, "git_before": None, "git_after": None,
        "errors": [], "process_cpu_seconds": None, "human_hours": None,
        "scope": "Software unit checks only; not benchmark, gateway or release approval",
    }
    try:
        for name in ("pytest", "numpy", "numba", "matplotlib"):
            try:
                receipt["runtime"]["packages"][name] = metadata.version(name)
            except metadata.PackageNotFoundError:
                receipt["runtime"]["packages"][name] = None
        receipt["source_before"] = pins(root, names)
        receipt["git_before"] = git_info(root)
        xml = output / "junit.xml"
        command = [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                   f"--junitxml={xml}", *tests]
        receipt["command"] = command
        env = {key: value for key, value in os.environ.items()
               if key not in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS")}
        env.update({**receipt["runtime"]["thread_limits"], "PYTHONUTF8": "1",
               "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0"})
        with (output / "stdout.log").open("xb") as stdout, (output / "stderr.log").open("xb") as stderr:
            result = subprocess.run(command, cwd=root, env=env, stdout=stdout, stderr=stderr,
                                    timeout=timeout, check=False)
        receipt["exit_code"] = result.returncode
        receipt["status"] = "FAILED" if result.returncode not in (0, 5) else "INCOMPLETE"
        receipt["junit_counters"] = junit_counts(xml)
        counts = receipt["junit_counters"]
        if result.returncode == 0 and counts["tests"] > counts["skipped"] and counts["failures"] == counts["errors"] == 0:
            receipt["status"] = "PASSED"
        else:
            receipt["status"] = "FAILED" if result.returncode not in (0, 5) else "INCOMPLETE"
    except subprocess.TimeoutExpired as error:
        receipt.update(status="TIMED_OUT")
        receipt["errors"].append(str(error))
    except KeyboardInterrupt:
        receipt.update(status="INTERRUPTED")
        receipt["errors"].append("User interrupted unit checks")
    except (OSError, ValueError, ET.ParseError, subprocess.SubprocessError) as error:
        receipt["errors"].append(f"{type(error).__name__}: {error}")
    finally:
        if receipt["source_before"] is not None:
            try:
                receipt["source_after"] = pins(root, source_names(root, tests))
                receipt["git_after"] = git_info(root)
                if (receipt["source_before"] != receipt["source_after"]
                        or receipt["git_before"] is None
                        or receipt["git_before"]["head"] != receipt["git_after"]["head"]):
                    receipt["status"] = "SOURCE_DRIFT"
                    receipt["errors"].append("Test sources or Git revision changed during the checks")
            except (OSError, ValueError, subprocess.SubprocessError) as error:
                receipt["status"] = "SOURCE_DRIFT"
                receipt["errors"].append(f"Source recheck failed: {error}")
        receipt["wall_seconds"] = time.monotonic() - started
        receipt["artifact_sha256"] = {name: sha((output / name).read_bytes())
                                      for name in ("stdout.log", "stderr.log", "junit.xml")
                                      if (output / name).is_file()}
        with (output / "receipt.json").open("x", encoding="utf-8") as stream:
            json.dump(receipt, stream, indent=2, allow_nan=False)
            stream.write("\n")
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("r05-candidate", "r05-offline", "all"), default="r05-offline")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout-seconds", type=int, default=600)
    args = parser.parse_args(argv)
    if not 1 <= args.timeout_seconds <= 1800:
        parser.error("unit-check timeout must be between 1 and 1800 seconds")
    output = (args.output or ROOT / "artifacts" / f"unit-checks-{uuid4().hex[:12]}").resolve()
    if output.exists() or output.is_symlink():
        parser.error("output must be a new directory")
    try:
        result = run_checks(ROOT, output, args.suite, args.timeout_seconds)
    except OSError as error:
        parser.error(str(error))
    print(f"{result['status']} | {output / 'receipt.json'}")
    return 0 if result["status"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
