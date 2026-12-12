"""Build a self-contained R04 or R05 Kaggle submission notebook without running it."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path("team/research/nmindui_20261209")
TEMPLATE = Path("team/submission/Team3_ThermoShift_R01_20261209.ipynb")
DEFAULT_MILESTONE = "R04_M01_20261210"
DEFAULT_R05_MILESTONE = "R05_M05_20261210"
STATUS = "PREPARED_NOT_KAGGLE_VERIFIED"
DEV_SMALL_SOURCE = "6cd9e21959cf7f833c32b432104d6a9dd71c4fb1"
BOOTSTRAP_SHA256 = "095232984e6d4d1f50f069566450497f68d6267d903ba1b0b213258a892c46cd"
ADAPTER_SHA256 = "6dfcc90565c841f0e000225e26616e827c31f781185fa4530738640dce62abad"
POLICY_SOURCES = (
    ("upstream", "nmindui_original.py", None),
    ("r01-wrapper", "policy.py", "from .nmindui_original import HeatBalanceDispatchPolicy"),
    ("r04-trim", "pressure_trim.py", "from .policy import Team3HeatBalancePolicy"),
)

R05_POLICY_SOURCES = (*POLICY_SOURCES, (
    "r05-ranking", "rank_trim.py",
    "from .pressure_trim import Team3FlowPreservingPressurePolicy, trim_pressure",
))


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _text_sha256(text):
    return _sha256(text.encode("utf-8"))


def _json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _cell(kind, cell_id, source):
    result = {
        "cell_type": kind,
        "id": cell_id,
        "metadata": {},
        "source": source.splitlines(keepends=True),
    }
    if kind == "code":
        ast.parse(source, filename=cell_id)
        result.update(execution_count=None, outputs=[])
    return result


def _template_code(template, index, expected_hash):
    cell = template["cells"][index]
    source = "".join(cell["source"])
    if cell["cell_type"] != "code" or _text_sha256(source) != expected_hash:
        raise ValueError(f"R01 template code cell {index} differs from the pinned original")
    return source


def _embed_policy(path, removed_import=None):
    original = (ROOT / path).read_bytes()
    canonical = original.decode("utf-8").replace("\r\n", "\n")
    source = canonical
    removed_imports = []
    if removed_import is not None:
        lines = source.splitlines(keepends=True)
        if lines.count(removed_import + "\n") != 1:
            raise ValueError(f"expected exactly one import line in {path}: {removed_import}")
        lines.remove(removed_import + "\n")
        source = "".join(lines)
        removed_imports.append(removed_import)
    tree = ast.parse(source, filename=path.as_posix())
    if any(isinstance(node, ast.ImportFrom) and node.level for node in ast.walk(tree)):
        raise ValueError(f"unexpected relative import in embedded source: {path}")
    return source, {
        "path": path.as_posix(),
        "original_sha256": _sha256(original),
        "canonical_original_sha256": _text_sha256(canonical),
        "embedded_sha256": _text_sha256(source),
        "removed_imports": removed_imports,
    }


def _source_revision(policy_sources):
    git = ("git", "--no-optional-locks")
    head = subprocess.check_output(
        (*git, "rev-parse", "--verify", "HEAD"), cwd=ROOT, text=True,
    ).strip()
    paths = [(SOURCE / filename).as_posix() for _, filename, _ in policy_sources]
    status = subprocess.check_output(
        (*git, "status", "--porcelain=v1", "--untracked-files=all", "--", *paths),
        cwd=ROOT, text=True,
    )
    return head, bool(status)


def _upload_guide(milestone, notebook_name, policy):
    if policy == "r05":
        evidence = (
            "R05 đang NOT RUN trên DEV-SMALL. Mức giảm mean loss khoảng 0,121% "
            "thuộc đối chứng R01/R04 đã kiểm. Điểm Kaggle của milestone này còn trống."
        )
    else:
        evidence = (
            "Con số khoảng 0,121% là giảm mean loss DEV-SMALL của đối chứng R01/R04,\n"
            "audit artifact gốc PENDING. Điểm Kaggle để trống đến khi có kết quả chính thức."
        )
    if policy == "r20":
        evidence = "R20 là earned margin mới; kết quả R04 hoặc CtrlX không chứng minh gain R20."
    if policy == "r25":
        evidence = "R25 so với R20. Điểm Public của R20 không phải kết quả của R25."
    if policy == "r27":
        evidence = "R27 học theo lịch sử từng phòng. Kết quả của R20 không dự báo điểm R27."
    return f"""# Upload {milestone} lên Kaggle

1. Import `{notebook_name}` vào Kaggle Code. Gắn dữ liệu cuộc thi chính thức
   `neurips-2026-smart-buildings`. Chọn CPU và tắt Internet.
2. Dùng **Save Version → Save & Run All**. Mở log của bản đã lưu để kiểm
   tra inference server chính thức. Notebook tự chứa policy và dùng các thư
   viện của môi trường Kaggle.
3. Nếu bản lưu chạy thành công và bạn muốn chấm điểm, dùng **Submit** trong
   giao diện cuộc thi. Kiểm tra hạn mức hiện trong giao diện trước khi dùng
   lượt nộp. Ghi lại notebook version, submission ID, trạng thái và điểm.

`{STATUS}`. Mốc này có notebook chuẩn bị để người dùng nộp thủ công.
{evidence}
"""


def build(output, *, milestone=None, note=None, policy="r04"):
    """Write a new milestone directory and return its provenance manifest."""
    if policy == "r04":
        selected_policy = "Team3FlowPreservingPressurePolicy"
        policy_sources = POLICY_SOURCES
        default_milestone = DEFAULT_MILESTONE
    elif policy == "r05":
        selected_policy = "Team3PostTrimRankingPolicy"
        policy_sources = R05_POLICY_SOURCES
        default_milestone = DEFAULT_R05_MILESTONE
    elif policy in ("r20", "r25", "r27"):
        selected_policy = "Team3EarnedMarginPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r20-margin", "earned_margin.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ))
        default_milestone = "R20_M36_20261211"
        if policy == "r25":
            selected_policy = "Team3DepartureAssignmentPolicy"
            policy_sources += (("r25-assignment", "departure_assignment.py",
                                "from .earned_margin import Team3EarnedMarginPolicy"),)
            default_milestone = "R25_M45_20261212"
        if policy == "r27":
            selected_policy = "Team3StoragePolicy"
            policy_sources += (("r27-storage", "storage_reachability.py",
                                "from .earned_margin import Team3EarnedMarginPolicy"),)
            default_milestone = "R27_M47_20261212"
    else:
        raise ValueError("policy must be r04, r05, r20, r25 or r27")
    if milestone is None:
        milestone = default_milestone
    if note is None:
        note = f"{policy.upper()} submission snapshot"
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", milestone):
        raise ValueError("milestone must be a filename-safe identifier")
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)

    template_raw = (ROOT / TEMPLATE).read_bytes()
    template = json.loads(template_raw)
    bootstrap = _template_code(template, 1, BOOTSTRAP_SHA256)
    original_adapter = _template_code(template, 4, ADAPTER_SHA256)
    adapter_base = "class SubmissionPolicy(Team3HeatBalancePolicy,"
    if original_adapter.count(adapter_base) != 1:
        raise ValueError("expected one submission policy declaration in the pinned R01 adapter")
    adapter = original_adapter.replace(
        adapter_base, f"class SubmissionPolicy({selected_policy},", 1,
    )
    provenance = json.loads((ROOT / SOURCE / "PROVENANCE.json").read_bytes())
    notice = (ROOT / SOURCE / "NOTICE").read_text(encoding="utf-8")
    license_cell = "".join(template["cells"][5]["source"])

    policy_cells = []
    source_records = []
    for cell_id, filename, import_line in policy_sources:
        source, record = _embed_policy(SOURCE / filename, import_line)
        record["cell_id"] = cell_id
        policy_cells.append(_cell("code", cell_id, source))
        source_records.append(record)
    if source_records[0]["embedded_sha256"] != provenance["upstream_source_sha256"]:
        raise ValueError("nmindui source differs from its pinned upstream SHA-256")

    executable = [
        _cell("code", "bootstrap", bootstrap),
        *policy_cells,
        _cell("code", "official-server", adapter),
    ]
    code_texts = ["".join(cell["source"]) for cell in executable]
    control_hash = _sha256(_json_bytes(code_texts))
    notebook_name = f"Team3_{milestone}.ipynb"
    source_git_head, numerical_source_dirty = _source_revision(policy_sources)
    manifest = {
        "milestone": milestone,
        "note": note,
        "status": STATUS,
        "notebook": notebook_name,
        "selected_policy": selected_policy,
        "control_sha256": control_hash,
        "control_sha256_scope": (
            "SHA-256 of the ordered code cell texts serialized as UTF-8 JSON "
            "with ensure_ascii=False, two-space indent and a final LF."
        ),
        "sources": source_records,
        "source_git_head": source_git_head,
        "numerical_source_dirty": numerical_source_dirty,
        "source_repository": "https://github.com/24021368-DucAnh/smart-buildings-hvac-2026",
        "builder_sha256": _sha256(Path(__file__).read_bytes()),
        "r01_template": {
            "path": TEMPLATE.as_posix(),
            "original_sha256": _sha256(template_raw),
            "bootstrap_sha256": BOOTSTRAP_SHA256,
            "original_adapter_sha256": ADAPTER_SHA256,
            "embedded_adapter_sha256": _text_sha256(adapter),
        },
        "upstream": {
            "author": provenance["upstream_author"],
            "url": provenance["upstream_url"],
            "revision": "376604497",
            "license": provenance["upstream_license_observed"],
            "source_sha256": provenance["upstream_source_sha256"],
        },
        "attribution": {
            "r01": "Inherited nmindui observer, online identification and dispatch; Team 3 reset wrapper",
            "r04_idea": "Pressure tightening from the Team 3 teammate proposal ac3e07c",
            "r04_team": "All-zone airflow constraint, isolated implementation, and encoded-action checks",
            "ai_assistance": "Codex assisted implementation, tests, notebook packaging and documentation",
            "human_hours": "UNKNOWN",
        },
        "dev_small_reference": {
            "evaluated_source_revision": DEV_SMALL_SOURCE,
            "relative_mean_loss_reduction_percent_approx": 0.121,
            "source": "Executed R01/R04 research notebook",
            "raw_artifact_audit_status": "VERIFIED",
        },
        "kaggle_score": None,
    }
    explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `Team3FlowPreservingPressurePolicy`.

{note}

Control SHA-256 `{control_hash}`. This binds the executable cells in order.

R01 inherits [nmindui V2]({provenance["upstream_url"]}) (Kaggle revision
`376604497`, Apache-2.0, source SHA-256 `{provenance["upstream_source_sha256"]}`)
and adds a reset wrapper. R04 follows the teammate's pressure-tightening idea
(`ac3e07c)) with Team 3's all-zone airflow constraint, isolated implementation
and encoded-action checks. Codex assisted implementation, tests and packaging.
Human hours are unknown.

The prior R01/R04 DEV-SMALL comparison showed about **0.121% lower mean loss**.
Its raw artifacts passed the offline audit. Kaggle leaderboard score is unverified.

Attach the official `neurips-2026-smart-buildings` competition data, select
CPU with Internet off, and save a version with **Save & Run All**. Inspect
that version's gateway log before using Kaggle's manual **Submit** action.

The embedded Team 3 files drop the two relative imports listed in notebook
metadata because their base classes are already defined in earlier cells.
The embedded server adapter selects R04 using the R01 handshake.
"""
    if policy == "r05":
        manifest["attribution"]["r05"] = "Team 3 experimental ranking by post-trim fan cost"
        manifest["dev_small_reference"] = {
            "status": "NOT_RUN",
            "comparison": "R04/R05",
            "r04_vs_r01_reference": {
                "evaluated_source_revision": DEV_SMALL_SOURCE,
                "relative_mean_loss_reduction_percent_approx": 0.121,
                "raw_artifact_audit_status": "VERIFIED",
                "evidence_path": (SOURCE / "R04_VERIFIED_RESULTS.json").as_posix(),
            },
        }
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.

R01 inherits [nmindui V2]({provenance["upstream_url"]}) (revision
`376604497`, Apache-2.0) with Team 3's reset wrapper. R04 develops a teammate's
pressure-tightening idea into a trim that preserves modeled flow for every
zone. R05 tests ranking candidate plans by fan cost after the trim. Codex
assisted implementation, tests and packaging. Team member hours are unknown.

R05 DEV-SMALL result is **NOT VERIFIED**. The audited reduction of about
**0.121%** belongs to R04 versus R01. The R05 Kaggle score is pending.

Attach the official `neurips-2026-smart-buildings` competition data and
select CPU with Internet off. Save a version with **Save & Run All** and
inspect the official inference server log before any manual submission.

The four embedded controller sources are bound to the hashes in
notebook metadata. The adapter selects R05 via the pinned R01 handshake.
"""
    if policy in ("r20", "r25", "r27"):
        manifest["attribution"]["r20"] = "Earned-margin idea from MorS1337 CtrlX; Team3 observed/estimated gating and daily reset, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R20"}
        explanation = f"""# Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

R20 adapts CtrlX's earned-margin idea to nmindui/R04. After the first scheduled
hour, zones gain up to 0.04 K of relaxation while observed and estimated air
remain inside the original comfort band. Violations remove credit faster;
night/startup clears credit, and released zones keep R04's targets. Relaxed
occupied targets keep at least 0.02 K inside the original comfort band. This is not a
comfort guarantee or measured gain. Source: MorS1337/sb26-stop-heating,
policies/ctrl_x.py, Apache-2.0; see R20_RESEARCH.md for the adaptation.
Inherited nmindui V2 is Apache-2.0. Codex assisted implementation and tests.
Control SHA256 `{control_hash}`. Human hours unknown. CPU, Internet OFF;
attach official competition data. Simulator and leaderboard status remain separate.
"""
    if policy == "r25":
        manifest["attribution"]["r25"] = "Count-constrained departure assignment, Team 3, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R20/R25"}
        explanation += """
R25 resolves a subset of ambiguous departures left unassigned by R20.
Integer least squares matches thermal signatures to the measured drop in
headcount. Only separated assignments count toward the inherited release
rule. Incorrect room attribution can reduce comfort.
"""
    if policy == "r27":
        manifest["attribution"]["r27"] = "Team 3 historical risk and inverse thermal storage, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R20/R27"}
        explanation += """
R27 learns which rooms were slow to warm up on prior mornings and computes
the latest linear air-temperature ramp meeting a thermal mass requirement.
If no ramp can meet it, R27 requests immediate recovery.
Capacity is an optimistic model bound. The approach assumes the temperature
history is informative for future mornings. No score or comfort guarantee.
"""
    notebook = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "cells": [
            _cell("markdown", "milestone", explanation),
            *executable,
            _cell("markdown", "license", license_cell + "\n## Attribution notice\n\n" + notice),
        ],
        "metadata": {
            "kernelspec": template["metadata"]["kernelspec"],
            "language_info": template["metadata"]["language_info"],
            "kaggle": {**template["metadata"]["kaggle"], "accelerator": "none"},
            "team3": manifest.copy(),
        },
    }
    notebook_bytes = _json_bytes(notebook)
    manifest["notebook_sha256"] = _sha256(notebook_bytes)
    files = {
        notebook_name: notebook_bytes,
        "manifest.json": _json_bytes(manifest),
        "UPLOAD.md": _upload_guide(milestone, notebook_name, policy).encode("utf-8"),
    }
    output.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        with (output / name).open("xb") as handle:
            handle.write(data)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--policy", choices=("r04", "r05", "r20", "r25", "r27"), default="r04")
    parser.add_argument("--milestone")
    parser.add_argument("--note")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    manifest = build(args.output, milestone=args.milestone, note=args.note, policy=args.policy)
    print(json.dumps({
        "notebook": str(args.output / manifest["notebook"]),
        "status": manifest["status"],
        "control_sha256": manifest["control_sha256"],
        "notebook_sha256": manifest["notebook_sha256"],
    }, indent=2))


if __name__ == "__main__":
    main()
