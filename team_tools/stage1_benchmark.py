"""Strict A Stage1 assembly across content-equivalent producer commits.

AI-assisted B adapter around the existing B02 assembler; no simulator/policy edits.
Historical receipts retain their producer HEADs and integrity limitations.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import zipfile

from team_tools.assemble_benchmark import assemble, digest, PROTECTED
from team_tools.benchmark import BenchmarkError, _read_summary, load_suite, scenario_key
from team_tools import run_batch

ROOT = Path(__file__).resolve().parents[1]
BASE = "6fb101e6932ba4c106c8d0d289ac8fe55a29abef"
STAGE1 = "e2c9ae5ae73917d55e37964726393e22ceb8e040"
LOADER = "team_tools/build_kaggle_trial.py"
PACKAGING = "0f6d5ebcc8e8fb6597d4a7b62bce925bb53d138e"
CHECKPOINT = "55343d420d1af85166f538793a2c8779c9fd8f44"
ENV_KEYS = ("python", "packages", "uv_lock_sha256", "thread_limits", "platform", "PYTHONHASHSEED")
COMPONENTS = ("total_normalized_productivity_regret", "total_normalized_energy_cost",
              "total_normalized_carbon_emission")


def expected_bootstrap():
    tree = ast.parse(git_bytes("show", PACKAGING + ":team_tools/run_batch.py"))
    stock = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == "EVALUATOR_BOOTSTRAP" for t in node.targets))
    old = "runpy.run_module('smart_buildings.evaluate', run_name='__main__')"
    replacement = ("from smart_buildings import evaluate as checkpoint_eval\n"
                   "    from team_tools.build_kaggle_trial import checkpoint_engine\n"
                   f"    checkpoint_eval.POLICY_MAP['member_a'] = checkpoint_engine('{STAGE1}')\n"
                   "    checkpoint_eval.main()")
    if stock.count(old) != 1:
        raise BenchmarkError("unexpected official evaluator wrapper")
    return stock.replace(old, replacement)


def input_paths(pin):
    result = {}
    for path, checksum in pin.items():
        path = path.replace("\\", "/")
        if path.startswith("smart_buildings/"):
            relative = path
        elif (re.match(r"^[A-Za-z]:/", path) or path.startswith("/")) and path.count("/smart_buildings/") == 1:
            relative = "smart_buildings/" + path.split("/smart_buildings/", 1)[1]
        else:
            raise BenchmarkError("unrecognized actual input path")
        if relative in result:
            raise BenchmarkError("duplicate actual input path alias")
        result[relative] = checksum
    return result


def verify_stage1_source(receipt, numerical_pin, bootstrap, expected_loader, actual_loader, actual_inputs):
    """Check effective content, never rewrite or equate producer commit IDs."""
    if receipt.get("source_guard") != "before_after_sha256_v1" or receipt.get("workers") != 1:
        raise BenchmarkError("Stage1 requires producer source guard and one worker")
    pin = receipt.get("numeric_sources_sha256", {})
    relative = {k: v for k, v in pin.items() if k.startswith(PROTECTED)}
    if relative != numerical_pin:
        raise BenchmarkError("Stage1 numerical source contents differ")
    extras = {k: v for k, v in pin.items() if k not in relative}
    if input_paths(extras) != input_paths(actual_inputs):
        raise BenchmarkError("Stage1 actual scenario/weather inputs differ")
    if receipt.get("evaluator_bootstrap") != bootstrap:
        raise BenchmarkError("effective Stage1 bootstrap/ref differs")
    if expected_loader.replace(b"\r\n", b"\n") != actual_loader.replace(b"\r\n", b"\n"):
        raise BenchmarkError("effective policy loader differs")


def verify_published_row(row, published):
    for key in ("experiment_id", "scenario", "policy", "receipt_sha256", "summary_sha256", "summary_binding"):
        if key not in row or key not in published or row[key] != published[key]:
            raise BenchmarkError("published evidence mismatch: " + key)


def paired_comparison(candidate, baseline):
    def keyed(rows):
        result = {}
        for row in rows:
            key = row["scenario"]
            if key in result or not math.isfinite(row["loss"]):
                raise BenchmarkError("duplicate/nonfinite paired case")
            result[key] = row["loss"]
        return result
    a, b = keyed(candidate), keyed(baseline)
    if not a or set(a) != set(b):
        raise BenchmarkError("paired scenarios must match exactly")
    delta = {k: a[k] - b[k] for k in sorted(a)}
    mean_a, mean_b = sum(a.values()) / len(a), sum(b.values()) / len(b)
    return dict(mean_loss=mean_a, baseline_mean_loss=mean_b,
                mean_delta=mean_a - mean_b,
                relative_mean_reduction=1 - mean_a / mean_b if mean_b else None,
                worst_case_loss=max(a.values()), baseline_worst_case_loss=max(b.values()),
                wins=sum(d < 0 for d in delta.values()), ties=sum(d == 0 for d in delta.values()),
                regressions=[k for k, d in delta.items() if d > 0], paired_delta=delta)


def git_bytes(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, stderr=subprocess.PIPE)


def producer_loader(directory, receipt):
    with zipfile.ZipFile(directory / "changed_files.zip") as archive:
        if LOADER in archive.namelist():
            return archive.read(LOADER)
    patch = (directory / "tracked_changes.patch").read_text(encoding="utf-8")
    if f"a/{LOADER}" in patch:
        raise BenchmarkError("loader patch without a source archive")
    return git_bytes("show", receipt["commit_sha"] + ":" + LOADER)


def selected_environment(receipt):
    env = receipt["runtime_environment"]
    return {k: env[k] for k in ENV_KEYS}


def components(directory, row):
    summary = _read_summary(directory / "results" / row["scenario"] / row["policy"] / "summary.json")
    values = {k: summary[k] for k in COMPONENTS}
    if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in values.values()):
        raise BenchmarkError("missing/nonfinite component totals")
    # These are the official signed normalized totals, NOT degrees/hours/kWh/kg.
    weights = {k: summary[k] for k in ("productivity_weight", "energy_weight", "carbon_weight")}
    if not all(isinstance(v, (int, float)) and math.isfinite(v) and v >= 0 for v in weights.values()) or sum(weights.values()) <= 0:
        raise BenchmarkError("invalid reward weights")
    reward = (weights["productivity_weight"] * values[COMPONENTS[0]]
              - weights["energy_weight"] * values[COMPONENTS[1]]
              - weights["carbon_weight"] * values[COMPONENTS[2]]) / sum(weights.values())
    if not math.isclose(reward, row["total_reward"], abs_tol=1e-6, rel_tol=1e-9):
        raise BenchmarkError("reward/component decomposition does not match")
    return dict(**values, **weights)


def run(stage1_dirs, baseline_dirs):
    manifest = ROOT / "configs/benchmark_manifest.yaml"
    _, expected = load_suite(manifest, "dev_small", ROOT)
    canonical = {scenario_key(p): {n: digest(ROOT / "smart_buildings/training_scenarios" / scenario_key(p) / n)
                 for n in ("config.gin", "config.yaml", "floor_plan.npy", "zone_map.npy")} for p in expected}
    manifest_hash = digest(manifest)
    # No edits to protected source, and the base/A-old numerical tree must match.
    git_bytes("diff", "--exit-code", BASE, "--", *PROTECTED)
    numerical_pin = run_batch.numeric_source_pin()
    loader = git_bytes("show", PACKAGING + ":" + LOADER)
    rows, source_evidence, environment = [], [], None
    seen = set()
    for raw_dir in stage1_dirs:
        directory = Path(raw_dir)
        receipt = _read_summary(directory / "run.json")
        head = receipt["commit_sha"]
        if not re.fullmatch("[0-9a-f]{40}", head):
            raise BenchmarkError("invalid producer HEAD")
        git_bytes("diff", "--exit-code", BASE, head, "--", *PROTECTED)
        raw = receipt["run_config"]["scenarios"]
        if len(raw) != 1 or raw[0] not in canonical or raw[0] in seen:
            raise BenchmarkError("extra/duplicate Stage1 scenario")
        key = raw[0]; seen.add(key)
        pair = [p for p in expected if scenario_key(p) == key]
        actual_loader = producer_loader(directory, receipt)
        actual_inputs = run_batch.scenario_input_pin(ROOT / "smart_buildings/training_scenarios", pair)
        verify_stage1_source(receipt, numerical_pin, expected_bootstrap(), loader, actual_loader, actual_inputs)
        env = selected_environment(receipt)
        if environment is None: environment = env
        if env != environment: raise BenchmarkError("different Stage1 runtime environments")
        result = assemble([directory], pair, ["member_a"], manifest_hash, head,
                          canonical_configs={key: canonical[key]})
        row = result["rows"][0]
        row["components"] = components(directory, row)
        row["producer_head"] = head
        rows.append(row)
        source_evidence.append(dict(experiment_id=directory.name, producer_head=head,
            loader_snapshot_sha256=hashlib.sha256(actual_loader).hexdigest(),
            loader_lf_sha256=hashlib.sha256(actual_loader.replace(b"\r\n", b"\n")).hexdigest()))
    if seen != set(canonical):
        raise BenchmarkError("missing Stage1 cases: " + str(sorted(set(canonical) - seen)))
    locked = json.loads(git_bytes("show", CHECKPOINT + ":team/submission/checkpoints/20261126-a-stage1-e2c9ae5.json"))
    stage1_by_key = {r["scenario"]: r for r in rows}
    for historical in locked["independently_verified_full_cases"]:
        verify_published_row(stage1_by_key[historical["scenario"]],
            dict(experiment_id=historical["run_id"], scenario=historical["scenario"], policy="member_a",
                 receipt_sha256=historical["receipt_sha256"], summary_sha256=historical["summary_sha256"],
                 summary_binding="producer_bound"))
    baseline_head = "3dd6b3a850354ea1eddfe58b9c8d2926f48bff31"
    git_bytes("diff", "--exit-code", BASE, baseline_head, "--", *PROTECTED)
    baseline_dirs = [Path(d) for d in baseline_dirs
                     if _read_summary(Path(d) / "run.json")["policy"] in ("member_a", "pid_water")]
    baseline = assemble(baseline_dirs, expected, ["member_a", "pid_water"], manifest_hash,
                        baseline_head, canonical_configs=canonical)
    published = json.loads(git_bytes("show", BASE + ":team/DEV_SMALL_RESULTS.json"))
    published_by_id = {r["experiment_id"]: r for r in published["rows"] if r["policy"] in ("member_a", "pid_water")}
    if {r["experiment_id"] for r in baseline["rows"]} != set(published_by_id):
        raise BenchmarkError("baseline experiment IDs differ from published suite")
    by_id = {p.name: p for p in baseline_dirs}
    for row in baseline["rows"]:
        verify_published_row(row, published_by_id[row["experiment_id"]])
        d = by_id[row["experiment_id"]]
        if selected_environment(_read_summary(d / "run.json")) != environment:
            raise BenchmarkError("Stage1 and baseline runtime environments differ")
        row["components"] = components(d, row)
    return dict(status="VERIFIED_FULL_SUITE_ASSEMBLY", suite="dev_small", step_count=8640,
        policy_ref=STAGE1, numerical_base=BASE, manifest_sha256=manifest_hash, scenario_count=5,
        rows=sorted(rows, key=lambda r: r["scenario"]),
        comparisons={p: paired_comparison(rows, baseline["policies"][p]["scenario_scores"])
                     for p in ("member_a", "pid_water")}, baseline_rows=baseline["rows"],
        source_evidence=source_evidence, numerical_source_file_count=len(numerical_pin),
        immutable_evidence_refs=dict(baseline=BASE, historical_stage1=CHECKPOINT, loader=PACKAGING),
        component_units="Signed official normalized totals, not occupied degree-hours, kWh or kgCO2.",
        provenance_note="Producer HEADs retained. Equivalent protected contents and effective Stage1 loader/ref checked. Legacy baseline summary hashes remain report-time evidence.",
        B05="OFF", B06="OFF", holdout_accessed=False, kaggle_score=None,
        human_G1_approval="UNVERIFIED", ai_assistance="Codex implementation and verification; A policy attributed to pinned group source.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage1-index", type=Path, required=True)
    parser.add_argument("--baseline-index", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = run(_read_summary(args.stage1_index)["run_dirs"], _read_summary(args.baseline_index)["run_dirs"])
        with args.output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")
        print(json.dumps(result["comparisons"], indent=2)); return 0
    except (BenchmarkError, OSError, ValueError, KeyError, subprocess.CalledProcessError, zipfile.BadZipFile) as error:
        print("INVALID STAGE1 ASSEMBLY: " + str(error), file=sys.stderr); return 2


if __name__ == "__main__": raise SystemExit(main())
