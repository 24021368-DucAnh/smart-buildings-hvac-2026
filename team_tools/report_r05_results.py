"""Export a portable report from a complete, verified R04/R05 DEV-SMALL audit."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory


AUDIT_SCHEMA = "r05-results-audit-v1"
BASELINE = "team3_flow_pressure_r04"
CANDIDATE = "team3_post_trim_rank_r05"
ROSTER = (
    "building_train_1/fairbanks_1",
    "building_train_2/denver_8",
    "building_train_4/phoenix_8",
    "building_train_5/atlanta_6",
    "building_train_7/singapore_6",
)
CLIMATES = ("Fairbanks", "Denver", "Phoenix", "Atlanta", "Singapore")
STEPS = 8640
COMPONENTS = ("comfort", "cost", "carbon")
LOSSES = ("loss", *(f"weighted_{name}_loss" for name in COMPONENTS))
METERS = ("electricity_energy_cost", "natural_gas_energy_cost", "total_energy_cost", "total_carbon_emitted")
METER_LABELS = ("Electricity cost", "Natural gas cost", "Total energy cost", "Carbon emitted")
TIMES = ("runtime_wall_s", "process_cpu_s")
ARM_ROLES = ("baseline", "candidate")
ARM_HASHES = ("manifest_snapshot_sha256", "receipt_sha256", "summary_sha256", "diagnostics_sha256",
              "measured_components_sha256")
SOURCE_ZIP_BINDINGS = ("expected_source_zip_sha256", "observed_source_zip_sha256")
SOURCE_HASHES = ("source_zip_sha256", "source_manifest_sha256", "benchmark_manifest_sha256",
                 "package_manifest_sha256", "package_notebook_sha256", *SOURCE_ZIP_BINDINGS)
REQUIRED_POLICY_FILES = ("nmindui_original.py", "policy.py", "pressure_trim.py", "rank_trim.py")
RESEARCH_DIR = "team/research/nmindui_20261209"
ORIGINAL_POLICY_SHA = "43c20dde6ed3a8d9c8afa4736e16a4dbc4e7ec39b43496e60ff9ef0189b33f0b"
MAX_AUDIT_BYTES = 8 * 1024 * 1024


class ReportError(ValueError):
    """The input cannot support a verified R05 results report."""


def require(condition, label):
    if not condition:
        raise ReportError(label)


def record(value, label):
    require(isinstance(value, dict), f"{label} must be an object")
    return value


def number(value, label, minimum=None):
    try:
        finite = type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        finite = False
    require(finite and (minimum is None or value >= minimum), f"invalid {label}")
    return value


def count(value, label):
    require(type(value) is int and 0 <= value <= sys.maxsize, f"invalid {label} count")
    return value


def close(actual, expected, label, *, abs_tol=0.0):
    number(actual, label)
    number(expected, label)
    require(math.isclose(actual, expected, rel_tol=1e-12, abs_tol=abs_tol), f"{label} mismatch")


def digest(value, digits, label):
    require(isinstance(value, str) and re.fullmatch(rf"[0-9a-f]{{{digits}}}", value), f"invalid {label}")
    return value


def validate_provenance(value):
    source = record(value, "provenance")
    require(source.get("strict_assembly") == "VERIFIED_FULL_SUITE_ASSEMBLY",
            "missing verified full suite assembly")
    portable = {"strict_assembly": "VERIFIED_FULL_SUITE_ASSEMBLY"}
    for key in ("source_sha", "snapshot_sha"):
        portable[key] = digest(source.get(key), 40, key)
    require(portable["source_sha"] != portable["snapshot_sha"], "Kaggle snapshot must be distinct from source")
    for key in (*SOURCE_HASHES, "results_zip_sha256", "summary_sha256"):
        portable[key] = digest(source.get(key), 64, key)
    require(all(portable[key] == portable["source_zip_sha256"] for key in SOURCE_ZIP_BINDINGS),
            "source ZIP pins disagree")

    pins = record(source.get("policy_source_sha256"), "policy source pins")
    policy_hashes = {}
    for name in (*REQUIRED_POLICY_FILES, "__init__.py", "policy_next.py"):
        path = f"{RESEARCH_DIR}/{name}"
        if path in pins or name in REQUIRED_POLICY_FILES:
            policy_hashes[path] = digest(pins.get(path), 64, name)
    require(policy_hashes[f"{RESEARCH_DIR}/nmindui_original.py"] == ORIGINAL_POLICY_SHA,
            "inherited policy SHA-256 mismatch")
    portable["policy_source_sha256"] = policy_hashes

    file_count = count(source.get("numeric_source_files_verified"), "verified source file")
    require(file_count >= len(policy_hashes), "verified source file count is too small")
    input_counts = record(source.get("input_files_verified_by_case"), "verified input counts")
    require(input_counts.keys() == set(ROSTER), "verified input counts do not match the locked roster")
    require(all(count(input_counts[key], "verified input file") > 0 for key in ROSTER),
            "missing verified scenario inputs")
    portable["numeric_source_files_verified"] = file_count
    portable["input_files_verified_by_case"] = {key: input_counts[key] for key in ROSTER}

    runtime = record(source.get("runtime"), "runtime")
    portable["runtime"] = {key: number(runtime.get(key), key, 0)
                           for key in ("driver_wall_s", "elapsed_wall_s_including_setup")}
    require(portable["runtime"]["driver_wall_s"] <= portable["runtime"]["elapsed_wall_s_including_setup"],
            "driver wall time exceeds notebook wall time")
    return portable


def validate_diagnostics(value, candidate):
    source = record(value, "diagnostics")
    counter_keys = ("occupancy_guarded_steps", "occupancy_ahu_on_steps", "occupancy_ahu_off_steps",
                    "on_plans", "eligible_plans", "trimmed_plans")
    if candidate:
        counter_keys += ("rank_evaluations", "rank_changed", "off_to_on")
    counters = {key: count(source.get(key), key) for key in counter_keys}
    require(counters["occupancy_guarded_steps"] == 0, "verified arm includes guarded actions")
    require(0 <= counters["trimmed_plans"] <= counters["eligible_plans"] <= counters["on_plans"]
            == counters["occupancy_ahu_on_steps"], "inconsistent trim counters")
    if candidate:
        decisions = counters["occupancy_ahu_on_steps"] + counters["occupancy_ahu_off_steps"]
        require(0 <= counters["off_to_on"] <= counters["rank_changed"] <= counters["rank_evaluations"]
                <= decisions, "inconsistent R05 ranking counters")
    for key in ("modeled_fan_Wh_before", "modeled_fan_Wh_after", "max_flow_relative_error"):
        counters[key] = number(source.get(key), key, 0)
    require(counters["modeled_fan_Wh_after"] <= counters["modeled_fan_Wh_before"],
            "modeled fan Wh increased during trim")
    require(counters["max_flow_relative_error"] <= 2e-6, "flow error exceeds verified bound")
    return counters


def validate_arm(value, policy, experiment_id):
    arm = record(value, "audit arm")
    require(arm.get("experiment_id") == experiment_id and arm.get("policy", policy) == policy,
            "wrong arm identity or policy")
    require(type(arm.get("total_steps", STEPS)) is int and arm.get("total_steps", STEPS) == STEPS,
            "wrong arm step count")
    metrics = {key: number(arm.get(key), key) for key in ("total_reward", *LOSSES)}
    for key in TIMES:
        metrics[key] = number(arm.get(key), key, 0)
    loss = number(metrics["loss"], "loss", 0)
    close(loss, abs(metrics["total_reward"] / STEPS), "loss from recorded total reward")
    totals = record(arm.get("weighted_loss_totals"), "weighted loss totals")
    metrics["weighted_loss_totals"] = {key: number(totals.get(key), f"weighted {key} total")
                                       for key in COMPONENTS}
    for component in COMPONENTS:
        close(metrics[f"weighted_{component}_loss"], totals[component] / STEPS, f"weighted {component} loss")
    total = math.fsum(metrics["weighted_loss_totals"].values())
    residual = arm.get("raw_component_residual")
    close(residual, total - abs(metrics["total_reward"]), "weighted component residual", abs_tol=1e-11)
    require(abs(total / STEPS - loss) <= 1e-8 + 1e-10 * loss, "weighted components do not reconcile to loss")
    metrics["raw_component_residual"] = residual

    measured = record(arm.get("measured"), "measured simulator totals")
    metrics["measured"] = {key: number(measured.get(key), key) for key in METERS}
    close(measured["total_energy_cost"], math.fsum((measured[METERS[0]], measured[METERS[1]])),
          "measured total energy cost")
    counters = validate_diagnostics(arm.get("diagnostics"), policy == CANDIDATE)
    modeled_fan_saved = counters["modeled_fan_Wh_before"] - counters["modeled_fan_Wh_after"]
    require("modeled_fan_Wh_saved" in arm, "missing modeled fan Wh field")
    if policy == CANDIDATE:
        close(arm["modeled_fan_Wh_saved"], modeled_fan_saved, "modeled fan Wh saved")
    else:
        require(arm["modeled_fan_Wh_saved"] is None, "unexpected baseline modeled fan Wh scalar")
    metrics.update(diagnostics=counters, modeled_fan_Wh_saved=arm["modeled_fan_Wh_saved"])
    return metrics


def validate_cases(value, raw_provenance, portable_provenance):
    require(isinstance(value, list) and len(value) == len(ROSTER), "expected five paired cases")
    require(tuple(record(case, "case").get("scenario") for case in value) == ROSTER,
            "cases do not match the locked scenario roster and order")
    prefix = raw_provenance.get("experiment_prefix")
    require(isinstance(prefix, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,47}", prefix),
            "invalid experiment prefix")
    arms = record(raw_provenance.get("arm_artifact_sha256"), "arm artifact pins")
    expected_ids = [f"{prefix}-{index:03}" for index in range(1, 2 * len(ROSTER) + 1)]
    require(arms.keys() == set(expected_ids), "arm artifact pins do not match the ten expected arms")
    cases = []
    for index, source in enumerate(value):
        case = {"scenario": ROSTER[index]}
        bindings = {}
        for offset, (role, policy) in enumerate(zip(ARM_ROLES, (BASELINE, CANDIDATE))):
            arm_id = expected_ids[index * 2 + offset]
            case[role] = validate_arm(source.get(role), policy, arm_id)
            hashes = record(arms[arm_id], "arm artifact pins")
            bindings[role] = {key: digest(hashes.get(key), 64, key) for key in ARM_HASHES}
            require(bindings[role]["manifest_snapshot_sha256"] == portable_provenance["benchmark_manifest_sha256"],
                    "arm manifest pin does not match benchmark manifest")
        case["arm_artifact_sha256"] = bindings
        baseline, candidate = (case[role] for role in ARM_ROLES)
        for metric in LOSSES:
            key = f"delta_{metric}"
            close(source.get(key), candidate[metric] - baseline[metric], key)
            case[key] = source[key]
        meter_deltas = record(source.get("delta_measured"), "measured deltas")
        for key in METERS:
            close(meter_deltas.get(key), candidate["measured"][key] - baseline["measured"][key], f"{key} delta")
        case["delta_measured"] = {key: meter_deltas[key] for key in METERS}
        cases.append(case)
    return cases


def validate_mean(value, cases):
    raw_mean = record(value, "audit mean")
    declared_losses = record(raw_mean.get("loss"), "mean policy losses")
    require(declared_losses.keys() == {BASELINE, CANDIDATE}, "mean policy set must be exactly R04 and R05")
    losses = {}
    for role, policy in zip(ARM_ROLES, (BASELINE, CANDIDATE)):
        losses[policy] = sum(case[role]["loss"] for case in cases) / len(ROSTER)
        close(declared_losses[policy], losses[policy], f"{role} mean loss")
    baseline, candidate = losses[BASELINE], losses[CANDIDATE]
    delta = candidate - baseline
    gain = (baseline - candidate) / baseline if baseline > 0 else None
    close(raw_mean.get("delta_loss"), delta, "mean loss delta")
    gain_key = "relative_mean_loss_reduction"
    require(gain_key in raw_mean, "missing relative mean loss reduction")
    if gain is not None:
        close(raw_mean[gain_key], gain, "relative mean loss reduction")
    else:
        require(raw_mean[gain_key] is None, "relative loss reduction requires a positive baseline mean")
    return {"loss": losses, "delta_loss": delta, gain_key: gain}


def validate_audit(audit):
    """Validate the audit contract and return only portable report fields."""
    audit = record(audit, "audit")
    require(audit.get("schema") == AUDIT_SCHEMA and audit.get("status") == "VERIFIED" and audit.get("errors") == [],
            "expected a VERIFIED r05-results-audit-v1 record with no errors")
    require(audit.get("observed_guard") is None, "verified audit includes a guard event")
    require(audit.get("suite") == "dev_small" and type(audit.get("steps")) is int and audit["steps"] == STEPS
            and type(audit.get("verified_arms")) is int and audit["verified_arms"] == 2 * len(ROSTER),
            "expected ten verified DEV-SMALL arms of 8,640 steps")
    provenance = validate_provenance(audit.get("provenance"))
    cases = validate_cases(audit.get("cases"), audit["provenance"], provenance)
    mean = validate_mean(audit.get("mean"), cases)
    gain = mean["relative_mean_loss_reduction"]
    loss, comfort = LOSSES[:2]
    gates = {
        "relative_mean_loss_reduction": gain is not None and gain >= 0.001,
        "per_case_total_loss_regression": all(case["candidate"][loss] - case["baseline"][loss] <= 1e-7
                                             for case in cases),
        "per_case_comfort_regression": all(case["candidate"][comfort] - case["baseline"][comfort] <= 1e-6
                                          for case in cases),
        "activation": any(case[role]["diagnostics"]["trimmed_plans"] > 0 for case in cases for role in ARM_ROLES),
        "source_and_input_provenance": True,
        "rank_change_activation": any(case["candidate"]["diagnostics"]["rank_changed"] > 0 for case in cases),
    }
    reported_gates = record(audit.get("gates"), "decision gates")
    require(all(type(value) is bool for value in reported_gates.values()) and reported_gates == gates,
            "decision gates disagree with complete paired data")
    decision = "ELIGIBLE_FOR_REVIEW" if all(gates.values()) else "KEEP_R04"
    require(audit.get("decision") == decision, "decision disagrees with the gates")
    return {
        "schema": "r05-results-report-v1", "input_schema": AUDIT_SCHEMA, "status": "VERIFIED",
        "decision": decision, "suite": "dev_small", "steps": STEPS, "verified_arms": 2 * len(ROSTER),
        "baseline_policy": BASELINE, "candidate_policy": CANDIDATE,
        "mean": mean, "cases": cases, "gates": gates, "provenance": provenance,
    }


def read_audit(path):
    def unique_fields(pairs):
        value = dict(pairs)
        require(len(value) == len(pairs), "audit JSON contains a duplicate object key")
        return value

    def finite_float(text):
        return number(float(text), "audit JSON number")

    with path.open("rb") as stream:
        raw = stream.read(MAX_AUDIT_BYTES + 1)
    require(len(raw) <= MAX_AUDIT_BYTES, "audit exceeds the input size limit")
    data = json.loads(raw, object_pairs_hook=unique_fields, parse_float=finite_float, parse_constant=finite_float)
    report = validate_audit(data)
    report["input_audit_sha256"] = hashlib.sha256(raw).hexdigest()
    return report


def table(headers, rows):
    return ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |",
            *("| " + " | ".join(map(str, row)) + " |" for row in rows)]


def signed(value):
    return f"{value:+}" if value else "0"


def render_markdown(data):
    cases, mean, gates = (data[key] for key in ("cases", "mean", "gates"))
    baseline, candidate = (mean["loss"][policy] for policy in (BASELINE, CANDIDATE))
    gain = mean["relative_mean_loss_reduction"]
    gain_text = f"{gain:.12%}" if gain is not None else "không xác định khi mean R04 bằng 0"
    meter_sums = [math.fsum(case["delta_measured"][key] for case in cases) for key in METERS]
    meter_rows = [(f"`{case['scenario']}`", *(signed(case["delta_measured"][key]) for key in METERS))
                  for case in cases]
    meter_rows.append(("**Tổng 5 ca**", *(signed(value) for value in meter_sums)))
    increase_count = sum(case["delta_weighted_comfort_loss"] > 0 for case in cases)
    rank_changes = sum(case["candidate"]["diagnostics"]["rank_changed"] for case in cases)
    explanation = ("R05 đạt các ngưỡng để nhóm xem xét." if data["decision"] == "ELIGIBLE_FOR_REVIEW"
                   else "Giữ R04 theo các ngưỡng xét duyệt trong bảng bên dưới.")
    lines = [
        "# R05 DEV-SMALL — Kết quả đối chứng với R04", "", "## Tóm tắt", "",
        f"**VERIFIED · {data['decision']}**. {explanation} Audit bao gồm 5 ca cố định, "
        "mỗi ca chạy cả R04 và R05 trong 8,640 bước.", "",
        f"Mean loss R04 **{baseline}**, R05 **{candidate}**, Δ **{signed(mean['delta_loss'])}**. "
        f"Mức giảm tương đối là **{gain_text}**. Loss thấp hơn tốt hơn.", "",
        f"Weighted comfort loss tăng ở **{increase_count}/5 ca**. Cộng 5 ca, chênh lệch "
        f"chi phí khí đốt tự nhiên ghi bởi simulator là **{signed(meter_sums[1])}**. "
        f"R05 ghi nhận **{rank_changes}** quyết định đổi phương án thắng.", "",
        "Phạm vi kết luận là bộ phát triển DEV-SMALL. Điểm leaderboard và quyết định phát hành của nhóm "
        "cần bằng chứng riêng.", "",
        "## Loss và các thành phần có trọng số", "",
        "Δ luôn bằng R05 trừ R04. Mean là trung bình đều 5 ca. Loss và các thành phần bên dưới tính trên mỗi bước.",
        "",
        *table(("Kịch bản", "Loss R04", "Loss R05", "Δ loss", "Δ comfort", "Δ cost", "Δ carbon"),
               ((f"`{case['scenario']}`", case["baseline"]["loss"], case["candidate"]["loss"],
                 *(signed(case[f"delta_{key}"]) for key in LOSSES)) for case in cases)), "",
        "![Chênh lệch loss R05 trừ R04 theo từng ca. Thanh âm là loss thấp hơn.](loss_delta.png)", "",
        "![Chênh lệch weighted comfort, cost và carbon loss. Mỗi ô có trục riêng.](component_delta.png)", "",
        "## Chi phí năng lượng và carbon trong simulator", "",
        "Chi phí dùng đơn vị tiền tệ trong reward. Carbon dùng đơn vị ghi bởi simulator. "
        "Dòng tổng cộng gộp đúng năm lượt đối chứng.", "",
        *table(("Kịch bản", *(f"Δ {label}" for label in METER_LABELS)), meter_rows), "",
        "## Ngưỡng xét duyệt", "",
    ]
    gate_rows = (
        ("Mean loss giảm ≥ 0.1%", "relative_mean_loss_reduction", gain_text),
        ("Δ loss mỗi ca ≤ 1e-7", "per_case_total_loss_regression", signed(max(case["delta_loss"] for case in cases))),
        ("Δ weighted comfort loss mỗi ca ≤ 1e-6", "per_case_comfort_regression",
         signed(max(case["delta_weighted_comfort_loss"] for case in cases))),
        ("Có trim áp suất", "activation", sum(case[role]["diagnostics"]["trimmed_plans"]
                                               for case in cases for role in ARM_ROLES)),
        ("Có đổi xếp hạng R05", "rank_change_activation", rank_changes),
        ("Nguồn và đầu vào đã audit", "source_and_input_provenance", "10 lượt"),
    )
    lines.extend(table(("Ngưỡng", "Mức ghi nhận", "Kết quả"),
                       ((label, value, "Đạt" if gates[key] else "Không đạt") for label, key, value in gate_rows)))
    provenance = data["provenance"]
    runtime = provenance["runtime"]
    lines.extend([
        "", "## Chẩn đoán và thời gian chạy", "",
        "Modeled fan Wh là ước tính chênh lệch trước và sau trim ngay trong từng policy, trước giới hạn AHU. "
        "Chỉ số điện ghi bởi simulator trong bảng trên là chi phí.", "",
        *table(("Kịch bản", "Trim R04/R05", "Đổi hạng R05", "Modeled fan Wh R04/R05",
                "Wall giây R04/R05", "CPU giây R04/R05"),
               ((f"`{case['scenario']}`",
                 " / ".join(str(case[role]["diagnostics"]["trimmed_plans"]) for role in ARM_ROLES),
                 case["candidate"]["diagnostics"]["rank_changed"],
                 " / ".join(str(case[role]["diagnostics"]["modeled_fan_Wh_before"]
                                - case[role]["diagnostics"]["modeled_fan_Wh_after"]) for role in ARM_ROLES),
                 *(" / ".join(str(case[role][key]) for role in ARM_ROLES) for key in TIMES)) for case in cases)),
        "",
        f"Wall time driver **{runtime['driver_wall_s']} s**, notebook kể cả setup "
        f"**{runtime['elapsed_wall_s_including_setup']} s**. Giờ công chưa có số liệu.", "",
        "## Bằng chứng", "",
        f"Snapshot chạy `{provenance['snapshot_sha']}` từ source `{provenance['source_sha']}`. "
        "[Số đầy đủ, thành phần, diagnostics và các hash đã đối chiếu](R05_RESULTS.json).", "",
        "[SHA-256 của audit đầu vào và các tệp xuất](export_manifest.json).", "",
    ])
    return "\n".join(lines)


def draw_delta_bars(axis, values, title, *, annotate=False):
    colors = ["#1A766D" if value < 0 else "#A64B29" if value > 0 else "#6B7280" for value in values]
    bars = axis.barh(range(len(CLIMATES)), values, color=colors, height=0.58)
    axis.set_yticks(range(len(CLIMATES)), CLIMATES)
    axis.invert_yaxis()
    axis.axvline(0, color="#334155", linewidth=0.8)
    axis.set_title(title)
    axis.set_xlabel("R05 − R04 per step")
    axis.ticklabel_format(axis="x", style="sci", scilimits=(-3, 3), useOffset=False)
    if annotate:
        axis.bar_label(bars, labels=[f"{value:+.3g}" if value else "0" for value in values], padding=4)
        bound = (max(abs(value) for value in values) or 1e-7) * 1.42
        axis.set_xlim(-bound, bound)


def render_figures(cases, output):
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import pyplot as plt

    figure, axis = plt.subplots(figsize=(8.5, 3.6), layout="constrained")
    try:
        draw_delta_bars(axis, [case["delta_loss"] for case in cases], "Paired loss change · Lower is better",
                        annotate=True)
        figure.savefig(output / "loss_delta.png", dpi=160)
    finally:
        plt.close(figure)

    figure, axes = plt.subplots(ncols=len(COMPONENTS), figsize=(12, 3.6), layout="constrained")
    try:
        figure.suptitle("Weighted loss components · Independent scales")
        for axis, metric in zip(axes, COMPONENTS):
            values = [case[f"delta_weighted_{metric}_loss"] for case in cases]
            draw_delta_bars(axis, values, metric.capitalize())
            if not any(values):
                axis.set_xlim(-1e-7, 1e-7)
        figure.savefig(output / "component_delta.png", dpi=160)
    finally:
        plt.close(figure)


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False, ensure_ascii=False) + "\n", encoding="utf-8")


def export(data, output):
    require(not output.exists() and not output.is_symlink(), "output directory must be new")
    output.parent.mkdir(parents=True, exist_ok=True)
    # Stage all files before claiming the requested destination. A failed render leaves no results folder.
    with TemporaryDirectory(prefix=".r05-report-", dir=output.parent) as temporary:
        stage = Path(temporary)
        (stage / "R05_RESULTS.md").write_text(render_markdown(data), encoding="utf-8")
        write_json(stage / "R05_RESULTS.json", data)
        render_figures(data["cases"], stage)
        files = sorted(stage.iterdir())
        manifest = stage / "export_manifest.json"
        provenance = data["provenance"]
        write_json(manifest, {
            "schema": "r05-results-export-v1", "status": data["status"], "decision": data["decision"],
            "input_audit_sha256": data["input_audit_sha256"],
            "source_hashes": {key: provenance[key] for key in (
                "source_sha", "snapshot_sha", *SOURCE_HASHES, "policy_source_sha256",
            )},
            "files_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in files},
        })
        output.mkdir(exist_ok=False)
        try:
            # The manifest is the last file moved into the new directory.
            for path in [*files, manifest]:
                path.rename(output / path.name)
        except OSError:
            for path in [*files, manifest]:
                (output / path.name).unlink(missing_ok=True)
            output.rmdir()
            raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        data = read_audit(args.audit)
        export(data, args.output)
    except ReportError as error:
        print(f"R05 report rejected: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, OverflowError, ImportError, RuntimeError) as error:
        print(f"R05 report export failed ({type(error).__name__})", file=sys.stderr)
        return 1
    print(f"{data['status']} | {data['decision']} | {args.output / 'R05_RESULTS.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
