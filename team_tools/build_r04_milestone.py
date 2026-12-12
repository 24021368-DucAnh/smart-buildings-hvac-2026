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
    "from .pressure_trim import Team3FlowPreservingPressurePolicy",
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
        imports = (removed_import,) if isinstance(removed_import, str) else removed_import
        for import_line in imports:
            if lines.count(import_line + "\n") != 1:
                raise ValueError(f"expected exactly one import line in {path}: {import_line}")
            lines.remove(import_line + "\n")
            removed_imports.append(import_line)
        source = "".join(lines)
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
    if policy == "r07":
        evidence = "R07 là candidate mới. Kết quả R04 không chứng minh gain của R07."
    if policy == "r08":
        evidence = "R08 là candidate mới. Kết quả R04/R07 không chứng minh gain của R08."
    if policy == "r09":
        evidence = "R09 là candidate mới. Ước tính từ log không thay kết quả simulator hoặc Kaggle."
    if policy == "r10":
        evidence = "R10 là candidate mới. Kết quả R08 không thay kết quả đối chứng R04/R10."
    if policy == "r11":
        evidence = "R11 là candidate mới; surrogate không phải tiết kiệm đo được."
    if policy == "r12":
        evidence = "R12 là candidate mới; điểm proxy không chứng minh gain closed loop."
    if policy == "r13":
        evidence = "R13 là candidate mới; kết quả R09 không chứng minh gain R13."
    if policy == "r14":
        evidence = "R14 là candidate mới; tiết kiệm dự báo hai bước không phải gain đo được."
    if policy == "r15":
        evidence = "R15 ghép R13/R14; không cộng gain riêng thành kết quả của bản ghép."
    if policy == "r24":
        evidence = "R24 là thử nghiệm. Một cặp Fairbanks chưa đủ để thay R04."
    if policy == "r26":
        evidence = "R26 chưa được xác nhận trên DEV hoặc Kaggle. Giữ R04."
    if policy == "r27":
        evidence = "R27 là bản nghiên cứu chưa xác nhận. Chờ so sánh R20 và R04."
    if policy == "r28":
        evidence = "R28 thăm dò độ tin cậy của quyết định thả phòng. Chờ kiểm chứng."
    if policy in ("r30", "r31", "r32", "r32t"):
        evidence = "R30 thăm dò R28C và bảo vệ phòng đang sưởi. Chưa xác nhận trên Kaggle."
    if policy in ("r31", "r32", "r32t"):
        evidence = "R31 thăm dò biên nhiệt riêng cho từng phía. Chưa có điểm Kaggle."
    if policy in ("r32", "r32t"):
        evidence = "Thử nghiệm tách nới và siết biên R31. Chưa có điểm Kaggle."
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
    elif policy == "r07":
        selected_policy = "Team3DemandWaterPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r07-water", "demand_water.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ))
        default_milestone = "R07_M17_20261211"
    elif policy == "r08":
        selected_policy = "Team3ForecastMarginPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r08-margin", "forecast_margin.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ))
        default_milestone = "R08_M20_20261211"
    elif policy == "r09":
        selected_policy = "Team3AdaptiveEmptyConfirmPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r09-empty", "empty_confirm.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ))
        default_milestone = "R09_M21_20261211"
    elif policy == "r10":
        selected_policy = "Team3StartupMarginPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r08-margin", "forecast_margin.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ), (
            "r10-startup", "startup_margin.py",
            "from .forecast_margin import Team3ForecastMarginPolicy",
        ))
        default_milestone = "R10_M22_20261211"
    elif policy == "r11":
        selected_policy = "Team3EconomicWaterPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r11-water", "economic_water.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ))
        default_milestone = "R11_M23_20261211"
    elif policy == "r12":
        selected_policy = "Team3EconomizerBreakpointPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r12-economizer", "economizer_breakpoint.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ))
        default_milestone = "R12_M24_20261211"
    elif policy == "r13":
        selected_policy = "Team3EmptyRecoveryPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r09-empty", "empty_confirm.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ), (
            "r13-recovery", "empty_recovery.py",
            "from .empty_confirm import Team3AdaptiveEmptyConfirmPolicy",
        ))
        default_milestone = "R13_M25_20261211"
    elif policy == "r14":
        selected_policy = "Team3TwoStepPulsePolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r14-pulse", "two_step_pulse.py", (
                "from .policy import Team3HeatBalancePolicy",
                "from .pressure_trim import Team3FlowPreservingPressurePolicy, trim_pressure",
            ),
        ))
        default_milestone = "R14_M28_20261211"
    elif policy == "r15":
        selected_policy = "Team3RecoveredPulsePolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r09-empty", "empty_confirm.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ), (
            "r13-recovery", "empty_recovery.py",
            "from .empty_confirm import Team3AdaptiveEmptyConfirmPolicy",
        ), (
            "r14-pulse", "two_step_pulse.py", (
                "from .policy import Team3HeatBalancePolicy",
                "from .pressure_trim import Team3FlowPreservingPressurePolicy, trim_pressure",
            ),
        ), (
            "r15-combined", "recovered_pulse.py", (
                "from .empty_recovery import Team3EmptyRecoveryPolicy",
                "from .two_step_pulse import Team3TwoStepPulsePolicy",
            ),
        ))
        default_milestone = "R15_M29_20261211"
    elif policy == "r22":
        selected_policy = "Team3EconomicHorizonPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r22-horizon", "economic_horizon.py", (
                "from .policy import Team3HeatBalancePolicy",
                "from .pressure_trim import Team3FlowPreservingPressurePolicy",
            ),
        ))
        default_milestone = "R22_M42_20261212"
    elif policy in ("r27", "r28", "r30", "r31", "r32", "r32t"):
        selected_policy = "Team3ClosingStepPolicy"
        default_milestone = "R27_M47_20261212"
        policy_sources = (*POLICY_SOURCES, (
            "r20-margin", "earned_margin.py",
            "from .pressure_trim import Team3FlowPreservingPressurePolicy",
        ), (
            "r27-close", "closing_step.py",
            "from .earned_margin import Team3EarnedMarginPolicy",
        ))
        if policy in ("r28", "r30", "r31", "r32", "r32t"):
            selected_policy = "Team3ReleaseConfidencePolicy"
            default_milestone = "R28_M48_20261212"
            policy_sources = (*policy_sources, (
                "r28-confidence", "release_confidence.py",
                "from .closing_step import Team3ClosingStepPolicy",
            ))
        if policy in ("r30", "r31", "r32", "r32t"):
            selected_policy = "Team3HeatedReleasePolicy"
            default_milestone = "R30_M50_20261212"
            policy_sources = (*policy_sources, (
                "r22-horizon", "economic_horizon.py", (
                    "from .policy import Team3HeatBalancePolicy",
                    "from .pressure_trim import Team3FlowPreservingPressurePolicy",
                ),
            ), (
                "r24-deadline", "deadline_start.py",
                "from .economic_horizon import Team3EconomicHorizonPolicy",
            ), (
                "r26c-recovery", "recovery_mpc.py", (
                    "from .deadline_start import Team3DeadlineStartPolicy",
                    "from .earned_margin import Team3EarnedMarginPolicy",
                ),
            ), (
                "r28c-cycle", "service_cycle.py", (
                    "from .closing_step import Team3ClosingStepPolicy",
                    "from .recovery_mpc import Team3RecoveryPolicy",
                ),
            ), (
                "r30-heat", "heated_release.py", (
                    "from .release_confidence import Team3ReleaseConfidencePolicy",
                    "from .service_cycle import Team3ServiceCyclePolicy",
                ),
            ))
        if policy in ("r31", "r32", "r32t"):
            selected_policy = "Team3DirectionalReservePolicy"
            default_milestone = "R31_M51_20261212"
            policy_sources = (*policy_sources, (
                "r31-reserve", "directional_reserve.py", (
                    "from .heated_release import Team3HeatedReleasePolicy",
                ),
            ))
        if policy in ("r32", "r32t"):
            selected_policy = "Team3RelaxOnlyPolicy" if policy == "r32" else "Team3TightenOnlyPolicy"
            default_milestone = "R32_M52_20261212" if policy == "r32" else "R32T_M52T_20261212"
            policy_sources = (*policy_sources, (
                "r32-split", "reserve_ablation.py", (
                    "from .directional_reserve import Team3DirectionalReservePolicy",
                ),
            ))
    elif policy in ("r23", "r24", "r26"):
        selected_policy = "Team3ExpectedRegretPolicy"
        policy_sources = (*POLICY_SOURCES, (
            "r22-horizon", "economic_horizon.py", (
                "from .policy import Team3HeatBalancePolicy",
                "from .pressure_trim import Team3FlowPreservingPressurePolicy",
            ),
        ), (
            "r24-deadline", "deadline_start.py",
            "from .economic_horizon import Team3EconomicHorizonPolicy",
        ) if policy in ("r24", "r26") else (
            "r23-regret", "expected_regret.py", (
                "from .economic_horizon import Team3EconomicHorizonPolicy",
                "from .policy import Team3HeatBalancePolicy",
            ),
        ))
        default_milestone = "R23_M43_20261212"
        if policy == "r24":
            selected_policy = "Team3DeadlineStartPolicy"
            default_milestone = "R24_M44_20261212"
        if policy == "r26":
            selected_policy = "Team3OpeningFeedbackPolicy"
            default_milestone = "R26_M46_20261212"
            policy_sources = (*policy_sources, (
                "r26-feedback", "opening_feedback.py",
                "from .deadline_start import Team3DeadlineStartPolicy",
            ))
    else:
        raise ValueError("policy must be r04, r05, r07, r08, r09, r10, r11, r12, r13, r14, r15, r22, r23, r24, r26, r27, r28, r30, r31, r32 or r32t")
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
    if policy == "r07":
        manifest["attribution"]["r07"] = "Team 3 demand-based water-temperature reset from published coil equations"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R07"}
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.

The controller inherits nmindui V2 (Apache-2.0), the Team 3 reset wrapper
and R04 all-zone pressure trim. R07 changes the hot-water temperature target
using coil demand, a 9-bar pressure reference and a 0.5 K downward reset per
step. It preserves unmet duty before current-water capacity clipping.
Codex assisted research, implementation, validation and packaging.
Human hours are unknown. R07 local and Kaggle results require their own receipts.

Attach official competition data, select CPU and disable Internet.
"""
    if policy == "r08":
        manifest["attribution"]["r08"] = "Team 3 signed issued-forecast quantile buffers; online pinball-gradient adaptation"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R08"}
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.
R08 inherits nmindui V2 (Apache-2.0), the Team 3 reset wrapper and R04 trim.
It learns separate occupied cold/hot buffers from stored issued forecasts,
using the existing two-call sensor alignment, a 48-sample warmup and bounded
online quantile updates. Water control follows R04. Quantile-gradient source:
Angelopoulos et al., arXiv:2307.16895. This is an experimental bounded buffer,
with no distribution-free comfort guarantee. Codex assisted research, code,
validation and packaging. Human hours are unknown. Results remain pending.

Attach official competition data, select CPU and disable Internet.
"""
    if policy == "r09":
        manifest["attribution"]["r09"] = "User-provided Team 3 adaptive empty-building confirmation, AI-assisted integration"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R09"}
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.
R09 inherits nmindui V2 (Apache-2.0), Team 3 reset and R04 pressure trim.
After an observed occupied day, it shortens the initial empty-building delay
using past peak headcount and first-arrival times, bounded by 15–60 minutes.
The geometric arrival model is a heuristic assumption, without a calibrated
false-arrival probability guarantee. Positive observed occupancy restores
comfort immediately. Earlier log estimates do not establish closed-loop gain.
Codex assisted integration, review, validation and packaging. Human hours unknown.

Attach official competition data, select CPU and disable Internet.
"""
    if policy == "r10":
        manifest["attribution"]["r10"] = "Team 3 startup-conditioned R08 forecast-error buffers, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R10"}
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.
R10 inherits R04 and applies R08's signed forecast buffers only after the
first occupied-schedule hour. Startup forecasts are excluded from calibration.
The original R04 startup targets and preheat apply during that first hour.
This tests the startup-regime hypothesis from R08, without a gain guarantee.
Inherited nmindui V2 is Apache-2.0. Codex assisted analysis and implementation.
Human hours unknown. Local and Kaggle results require separate receipts.

Attach official competition data, select CPU and disable Internet.
"""
    if policy == "r11":
        manifest["attribution"]["r11"] = "Team 3 steady pump/boiler surrogate, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R11"}
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.
R11 minimizes a steady pump/boiler-loss surrogate and may raise the active
water target, retaining R04's idle timeout. Tank charging and future demand
are omitted from the surrogate; its savings are not measured energy gains.
Inherited nmindui V2 is Apache-2.0. Codex assisted analysis and implementation.
Human hours unknown. Full local and Kaggle results remain separate evidence.
Attach official competition data, select CPU and disable Internet.
"""
    if policy == "r12":
        manifest["attribution"]["r12"] = "Team 3 mixed-air breakpoint candidates, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R12"}
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.
R12 adds continuous recirculation candidates where mixed air reaches an existing
supply target. The original grid, thermal model, fan/chiller/reheat objective,
ventilation limits and R04 pressure trim remain. This is not full continuous
HVAC optimization or a gain guarantee. Inherited nmindui V2 is Apache-2.0.
Codex assisted analysis and implementation. Human hours unknown.
Attach official competition data, select CPU and disable Internet.
"""
    if policy == "r13":
        manifest["attribution"]["r13"] = "Team 3 R09 empty-day recovery prior, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R13"}
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.
R13 combines R09 with a recovery-aware preheat ceiling after an observed empty
day. It uses the inherited mass time constant; the existing lead request and
target ramp remain. Additional preheat can cost more energy than it saves.
R09 results do not establish R13 gain. Inherited nmindui V2 is Apache-2.0.
Codex assisted analysis and implementation. Human hours unknown.
Attach official competition data, select CPU and disable Internet.
"""
    if policy == "r14":
        manifest["attribution"]["r14"] = "Team 3 two-step pulse/coast comparison, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R14"}
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.
R14 compares R04 for two predicted steps with a first-step target interval
computed backward from a comfortable predicted OFF step. It selects the pulse only within the inherited target
bands and at lower modeled two-step cost, then replans next call. Shared-pump
power uses other groups' prior issued heat. Tank charging and future weather/
load changes remain omitted from this proxy. This is
an experimental finite-action lookahead, not global optimality or comfort
certification. Inherited nmindui V2 is Apache-2.0; Codex assisted the adaptation.
Human hours unknown. Full local and Kaggle results are separate evidence.
Attach official competition data, select CPU and disable Internet.
"""
    if policy == "r15":
        manifest["attribution"]["r15"] = "Team 3 composition of R13 recovery and R14 pulse planning, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R15"}
        explanation = f"""# ThermoShift / Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells in order.
R15 combines R13 recovery after an observed early-confirmed empty day with
R14's occupied two-step pulse/coast comparison. The inherited online learner
updates once per real call. Individual R13/R14 results do not establish the
combination's gain. The recovery ceiling and pulse energy proxy retain their
recorded model limits, including uncertain thermal mass, constant forecast
load/weather and omitted tank charging. This is not a globally optimal MPC
or a comfort certificate. The nmindui V2 base is Apache-2.0; Codex assisted
composition, checks and packaging. Human hours unknown. Attach the official
competition data, select CPU and disable Internet. Kaggle score unverified.
"""
    if policy == "r22":
        manifest["attribution"]["r22"] = "Team 3 NumPy CEM economic horizon on inherited thermal balances, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R22"}
        explanation = f"""# Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds ordered executable cells.
R22 searches continuous AHU trajectories over twelve five-minute steps with
CEM and executes only the first action. Each zone uses its inherited learned
heat balance. The forecast assumes constant weather, water and load; it is
not a probabilistic ensemble or official reward model. First-step uncertainty
and terminal comfort/energy-debt checks are modeled checks, not a comfort guarantee.
The R04 reference continuation uses fixed AHU settings, not its entire future
dispatcher. Water-loop commands remain inherited. See R22_RESEARCH.md for
sources, formulae and evaluation. New NumPy planner is AI-assisted; nmindui
V2 remains Apache-2.0. Human hours unknown. No gain is claimed by packaging.
Attach competition data, select CPU and disable Internet.
"""
    if policy == "r23":
        manifest["attribution"]["r23"] = "Team 3 expected normalized-regret MPC with analytic Gaussian shortfall, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R23"}
        explanation = f"""# Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds ordered executable cells.
R23 searches continuous 60-minute AHU profiles and explicit ON/OFF modes,
evaluating expected per-person
shortfall and normalized energy/carbon with public configuration priors.
Gaussian shortfall uses analytic truncated-normal moments, not quadrature.
Current aggregate occupancy is held across the horizon; room shares come
from past inferred departures. Independence and Gaussian noise are assumptions;
error scale is an uncalibrated proxy from capped absolute innovations.
All future losses share one conversion coefficient. Gas month, holidays,
nondefault normalization and water-tank transients remain unknown. This is
reward-informed optimization, not the exact hidden reward or a comfort proof.
R04 remains reference; no gain follows from packaging. Source/AI attribution
is in R23_RESEARCH.md. SciPy is required alongside NumPy. Attach competition
data, select CPU and disable Internet. Human hours unknown.
"""
    if policy == "r24":
        manifest["attribution"]["r24"] = "AI-assisted optimal start using R22 thermal rollout primitives"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R24"}
        explanation = f"""# Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}` binds the executable cells.
R24 forecasts the cost of delayed AHU starts during empty preheat.
It checks each room at a common deadline and prices residual thermal debt.
Forecasts assume constant loads, weather and capped water temperature.
R04 handles actual ON commands and all occupied steps. Model feasibility
cannot guarantee comfort. AI-assisted research using Team 3 R22 and
nmindui V2 (Apache-2.0). No performance or release claim. CPU, Internet off.
"""
    if policy == "r26":
        manifest["attribution"]["r26"] = "AI-assisted opening feedback on Team 3 R24/R22"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R04/R26"}
        explanation = f"""# Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}`. R26 caps R24 preheat deferrals per AHU using
cold readings from previous occupied openings. A full clean opening hour
earns one tick back. R04 handles occupied dispatch. Team 3 AI-assisted,
based on R24, R22 and nmindui V2 (Apache-2.0). No performance claim.
"""
    if policy in ("r27", "r28", "r30", "r31", "r32", "r32t"):
        manifest["attribution"]["r20"] = "CtrlX adaptation: https://github.com/MorS1337/sb26-stop-heating (Apache-2.0)"
        manifest["attribution"]["r27"] = "Team 3 closing boundary, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R20/R27"}
        explanation = f"""# Team 3 — {milestone}

**{STATUS}**. Selected policy `{selected_policy}`.

{note}

Control SHA-256 `{control_hash}`. R27 ends normal AHU service one verified
five-minute tick before the configured evening transition. R20 adapts CtrlX
(https://github.com/MorS1337/sb26-stop-heating) over R04 and nmindui V2
(Apache-2.0). AI-assisted. No claim of improved score or guaranteed comfort.
"""
    if policy == "r28":
        manifest["attribution"]["r28"] = "Team 3 release confidence, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R27/R28"}
        explanation += "\nR28 checks recent local noise before allowing an inferred vacant zone to relax.\n"
    if policy in ("r30", "r31", "r32", "r32t"):
        manifest["attribution"]["r30"] = "AI-assisted R28 (5d866e4) and team R28C (3597b26) with reheat condition"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R28C/R30"}
        explanation += ("\nR30 combines Team 3 Recovery MPC and Closing Step (R28C) with R28 "
                        "local innovation checks only after four consecutive modeled reheat steps.\n")
    if policy in ("r31", "r32", "r32t"):
        manifest["attribution"]["r31"] = "Team 3 directional reserve over R30, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R30/R31"}
        explanation += "R31 adjusts each side using the past hour of signed errors."
    if policy in ("r32", "r32t"):
        direction = "relaxation" if policy == "r32" else "tightening"
        manifest["attribution"][policy] = f"Team 3 R31 {direction} only, AI-assisted"
        manifest["dev_small_reference"] = {"status": "NOT_RUN", "comparison": "R30/R31/R32/R32T"}
        explanation += f" This experiment enables only {direction} relative to R30."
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
    parser.add_argument("--policy", choices=("r04", "r05", "r07", "r08", "r09", "r10", "r11", "r12", "r13", "r14", "r15", "r22", "r23", "r24", "r26", "r27", "r28", "r30", "r31", "r32", "r32t"), default="r04")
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
