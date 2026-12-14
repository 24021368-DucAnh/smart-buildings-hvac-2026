"""Verification helpers for published JSON experiment evidence."""

import json
import math
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_DIR = ROOT / "evidence"
DEV_SMALL = (
    "building_train_1/fairbanks_1",
    "building_train_2/denver_8",
    "building_train_4/phoenix_8",
    "building_train_5/atlanta_6",
    "building_train_7/singapore_6",
)
R42_ARMS = ("R04", "M50", "R41", "R42")


def read_evidence(name: str) -> dict:
    return json.loads((EVIDENCE_DIR / f"{name}.json").read_text(encoding="utf-8"))


def _require_nonneg_int(value, label: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"invalid sample count for {label}: {value!r}")
    return value


def pool_r41_forecasts(diagnostics: list[dict]) -> dict:
    """Aggregate 1-step R41 temperature forecast metrics weighted by zone-step count."""
    scored = [_require_nonneg_int(d["ml_scored_zone_steps"], "ml_scored_zone_steps") for d in diagnostics]
    total = sum(scored)
    if total <= 0:
        raise ValueError("missing predictions")

    def weighted(key: str, power: int = 1) -> float:
        values = [d[key] for d in diagnostics]
        if not all(math.isfinite(v) for v in values):
            raise ValueError(f"non-finite forecast metric: {key}")
        return math.fsum(n * (v ** power) for n, v in zip(scored, values, strict=True)) / total

    metrics: dict = {"n": total}
    for model in ("hold", "physics", "rls", "mix"):
        metrics[model] = {
            "mae_K": weighted(f"ml_mae_{model}_K"),
            "rmse_K": math.sqrt(weighted(f"ml_rmse_{model}_K", 2)),
        }
    for key in ("ml_cov_plus", "ml_cov_minus", "ml_interval_coverage"):
        metrics[key] = weighted(key)

    transient = [
        _require_nonneg_int(d["ml_transient_zone_steps"], "ml_transient_zone_steps")
        for d in diagnostics
    ]
    if any(t > s for t, s in zip(transient, scored, strict=True)):
        raise ValueError("transient count exceeds scored count")
    trans_n = sum(transient)
    metrics["transient_n"] = trans_n
    if trans_n:
        for model in ("physics", "mix"):
            key = f"ml_transient_mae_{model}_K"
            values = [d[key] for d in diagnostics]
            if not all(math.isfinite(v) for v in values):
                raise ValueError(f"non-finite forecast metric: {key}")
            metrics[model]["transient_mae_K"] = (
                math.fsum(n * v for n, v in zip(transient, values, strict=True)) / trans_n
            )
    return metrics


def summarize_r42_gate(cases: list[dict]) -> dict:
    """Evaluate R42 submission gate against M50 and R04 (strict per-case and mean checks)."""
    if tuple(c["case"] for c in cases) != DEV_SMALL:
        raise ValueError("wrong or missing DEV-SMALL cases")
    for case in cases:
        if set(case["arms"]) != set(R42_ARMS):
            raise ValueError("incomplete comparison arms")
        for arm in case["arms"].values():
            loss, comfort, cost, carbon = arm["values"]
            if arm["guarded"] != 0:
                raise ValueError("fallback observed")
            if not all(math.isfinite(v) for v in (loss, comfort, cost, carbon)):
                raise ValueError("non-finite loss component")
            if loss <= 0 or abs(loss - comfort - cost - carbon) >= 1e-8:
                raise ValueError("invalid loss decomposition")

    means = {arm: mean(c["arms"][arm]["values"][0] for c in cases) for arm in R42_ARMS}
    failed = {}
    for base in R42_ARMS[:-1]:
        failed[base] = [
            c["case"]
            for c in cases
            if c["arms"]["R42"]["values"][0] - c["arms"][base]["values"][0] > 1e-7
            or c["arms"]["R42"]["values"][1] - c["arms"][base]["values"][1] > 1e-6
        ]
    passed = all(means["R42"] < means[base] and not failed[base] for base in ("M50", "R04"))
    return {
        "mean_loss": means,
        "failed_cases": failed,
        "gate_passed": passed,
        "reduction_pct": {arm: 100.0 * (1.0 - means["R42"] / means[arm]) for arm in R42_ARMS[:-1]},
    }
