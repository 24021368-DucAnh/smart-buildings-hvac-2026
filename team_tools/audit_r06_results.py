"""Audit a frozen Kaggle CPU R06 export using its original local delivery package."""

from __future__ import annotations

import argparse
import ast
from contextlib import contextmanager
import csv
from functools import partial
import hashlib
import json
from pathlib import Path
import re
import tempfile
import zipfile
import zlib

from team_tools import audit_r04_results as shared
from team_tools import build_kaggle_r06_cpu as builder
from team_tools import run_nmindui_r06 as runner
from team_tools.benchmark import BenchmarkError


SUMMARY_MEMBER = "r06-summary.json"
AUDIT_SCHEMA = "r06-results-audit-v1"
RUNNER_SOURCE = builder.RUNNER_MODULE.replace(".", "/") + ".py"


def read_json_bytes(path, label):
    with path.open("rb") as stream:
        data = stream.read(shared.MAX_JSON_BYTES + 1)
    if len(data) > shared.MAX_JSON_BYTES:
        raise BenchmarkError(f"{label} exceeds audit size limit")
    return data


def literal_assignment(module, name):
    values = [node.value for node in module.body if isinstance(node, ast.Assign)
              and any(isinstance(target, ast.Name) and target.id == name for target in node.targets)]
    if len(values) != 1:
        raise BenchmarkError(f"expected one notebook literal assignment to {name}")
    return ast.literal_eval(values[0])


def package_pins(manifest_path):
    """Derive the export identity from a trusted local manifest and notebook."""
    manifest_bytes = read_json_bytes(manifest_path, "local package manifest")
    manifest = shared.decode_json(manifest_bytes, "local package manifest")
    shared.require_fields(manifest, {"notebook": builder.NOTEBOOK_NAME, "source_zip": builder.SOURCE_NAME,
                                     "runner_module": builder.RUNNER_MODULE}, "local package manifest")
    shared.require_equal(manifest["protocol"]["policies"], list(runner.POLICIES), "local package policies")
    for key, length in (("source_sha", 40), ("source_zip_sha256", 64), ("notebook_sha256", 64)):
        value = manifest.get(key)
        if not isinstance(value, str) or not re.fullmatch(rf"[0-9a-f]{{{length}}}", value):
            raise BenchmarkError(f"invalid local package {key}")

    notebook_bytes = read_json_bytes(manifest_path.parent / builder.NOTEBOOK_NAME, "local package notebook")
    notebook_sha = manifest.pop("notebook_sha256")
    shared.require_equal(hashlib.sha256(notebook_bytes).hexdigest(), notebook_sha, "package notebook SHA-256")
    notebook = shared.decode_json(notebook_bytes, "local package notebook")
    shared.require_equal(notebook["metadata"]["project_provenance"], manifest, "notebook provenance metadata")
    helpers = [cell["source"] for cell in notebook["cells"]
               if cell.get("cell_type") == "code" and cell.get("id") == "helpers"]
    shared.require_equal(len(helpers), 1, "notebook helpers cell count")
    source = helpers[0]
    module = ast.parse("".join(source) if isinstance(source, list) else source)
    shared.require_equal(literal_assignment(module, "POLICIES"), runner.POLICIES, "notebook policy literals")
    embedded = literal_assignment(module, "SOURCE_MANIFEST")
    # Use the same ordering, escaping and trailing newline as the frozen export.
    exported_manifest = (json.dumps(embedded, indent=2, allow_nan=False) + "\n").encode("utf-8")
    shared.require_equal(shared.decode_json(exported_manifest, "embedded source manifest"), manifest,
                         "notebook source manifest literal")
    return {
        "source_sha": manifest["source_sha"], "source_zip_sha256": manifest["source_zip_sha256"],
        "source_manifest_sha256": hashlib.sha256(exported_manifest).hexdigest(),
        "package_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "package_notebook_sha256": notebook_sha,
    }


def verify_diagnostic_arm(verify_arm, job, *args):
    # The shared arm verifier binds diagnostic bytes and raises any observed guard first.
    metrics, environment = verify_arm(job, *args)
    diagnostics = metrics["diagnostics"]
    label = job.directory.name
    count_keys = ("occupancy_ahu_on_steps", "occupancy_ahu_off_steps", "on_plans", "eligible_plans", "trimmed_plans")
    for key in count_keys:
        if type(diagnostics.get(key)) is not int:
            raise BenchmarkError(f"{label}: expected integer {key}")
    on, off, on_plans, eligible, trimmed = (diagnostics[key] for key in count_keys)
    if off < 0 or not 0 <= trimmed <= eligible <= on_plans == on:
        raise BenchmarkError(f"{label}: inconsistent occupancy and trim counters")

    before, after, flow_error = (runner.core._number(diagnostics.get(key), f"{label} {key}", minimum=0)
                                 for key in ("modeled_fan_Wh_before", "modeled_fan_Wh_after",
                                             "max_flow_relative_error"))
    if after > before or flow_error > 2e-6:
        raise BenchmarkError(f"{label}: invalid fan or airflow diagnostics")

    if job.policy == runner.CANDIDATE:
        evaluations, changed, off_to_on = (diagnostics.get(name) for name in (
            "rank_evaluations", "rank_changed", "off_to_on",
        ))
        if any(type(count) is not int for count in (evaluations, changed, off_to_on)):
            raise BenchmarkError(f"{label}: expected integer R06 rank counters")
        if not runner.valid_guard(diagnostics):
            raise BenchmarkError(f"{label}: invalid R06 component guard diagnostics")
        if not 0 <= off_to_on <= changed <= evaluations <= on + off:
            raise BenchmarkError(f"{label}: inconsistent R06 rank counters")
    return metrics, environment


@contextmanager
def configured_audit(pins):
    settings = {
        "SOURCE_SHA": pins["source_sha"], "SOURCE_ZIP_SHA256": pins["source_zip_sha256"],
        "SOURCE_MANIFEST_SHA256": pins["source_manifest_sha256"],
        "KAGGLE_WORKSPACE": ".r06-work", "SNAPSHOT_BRANCH": "kaggle-r06-snapshot",
        "SUMMARY_MEMBER": SUMMARY_MEMBER, "AUDIT_SCHEMA": AUDIT_SCHEMA,
        "SHARED_MODULES": (*shared.SHARED_MODULES, "team_tools/run_nmindui_r05.py", RUNNER_SOURCE),
        "verify_arm": partial(verify_diagnostic_arm, shared.verify_arm),
    }
    previous = {name: getattr(shared, name) for name in settings}
    with runner.configured_core():
        try:
            vars(shared).update(settings)
            yield
        finally:
            vars(shared).update(previous)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("--results-zip", "--summary", "--source-zip", "--output"):
        parser.add_argument(flag, type=Path, required=True)
    parser.add_argument("--package-manifest", type=Path, required=True,
                        help="trusted local manifest.json from the original R06 package, beside its notebook")
    args = parser.parse_args(argv)
    try:
        args.output.mkdir(parents=True, exist_ok=False)
    except OSError as error:
        parser.error(f"output must be a fresh directory: {error}")

    audit = {
        "schema": AUDIT_SCHEMA, "status": "INCONCLUSIVE", "decision": "INCONCLUSIVE",
        "gates": None, "mean": None, "cases": [], "errors": [], "verified_arms": 0, "provenance": {},
    }
    try:
        pins = package_pins(args.package_manifest)
        provenance = audit["provenance"]
        provenance.update(pins, expected_source_zip_sha256=pins["source_zip_sha256"])
        external_summary = read_json_bytes(args.summary, "downloaded summary")
        with (args.source_zip.open("rb") as source, args.results_zip.open("rb") as results,
              tempfile.TemporaryDirectory(prefix="r06-audit-") as temporary):
            source_digest = hashlib.file_digest(source, "sha256").hexdigest()
            provenance["observed_source_zip_sha256"] = source_digest
            shared.require_equal(source_digest, pins["source_zip_sha256"], "known frozen source ZIP SHA-256")
            provenance.update(results_zip_sha256=hashlib.file_digest(results, "sha256").hexdigest(),
                              summary_sha256=hashlib.sha256(external_summary).hexdigest())
            source.seek(0)
            results.seek(0)
            with (configured_audit(pins), zipfile.ZipFile(source) as source_zip,
                  zipfile.ZipFile(results) as results_zip):
                verified = shared.verify_results(results_zip, source_zip, external_summary, Path(temporary))
                # The shared verifier checks exact gate keys and recomputed values.
                # Check each field individually to distinguish booleans from 0 and 1.
                for name in (SUMMARY_MEMBER, "raw/report.json"):
                    gates = shared.decode_json(results_zip.read(name), name)["gates"]
                    shared.require_fields(gates, verified["gates"], f"{name} gates")
                verified.update(suite=runner.core.SUITE, steps=runner.core.FULL_STEPS)
        verified["provenance"] = {**provenance, **verified["provenance"]}
        json.dumps(verified, allow_nan=False)
        audit.update(verified)
    except shared.GuardRejected as error:
        audit.update(decision="KEEP_R04", observed_guard=error.evidence, verified_arms=error.verified_arms)
        audit["errors"].append(str(error))
    except (OSError, ValueError, KeyError, TypeError, AttributeError, OverflowError, SyntaxError,
            IndexError, RuntimeError, EOFError, zipfile.BadZipFile, csv.Error, zlib.error) as error:
        audit["errors"].append(f"{type(error).__name__}: {error}")

    shared.write_cases(args.output / "cases.csv", audit["cases"])
    with (args.output / "audit.json").open("x", encoding="utf-8") as stream:
        json.dump(audit, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(f"{audit['status']} | {args.output / 'audit.json'}")
    return 0 if audit["status"] == "VERIFIED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
