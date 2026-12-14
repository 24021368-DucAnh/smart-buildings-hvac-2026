"""Cross-check published R38, R41, and R42 evidence JSON files without running the simulator."""

import math
from statistics import mean

import pytest

from team_tools.evidence_check import DEV_SMALL, pool_r41_forecasts, read_evidence, summarize_r42_gate

EXTRA_TRAIN8 = ("building_train_8/fairbanks_8", "building_train_8/denver_6")


@pytest.mark.parametrize(
    "suite,cases,occupied",
    [("dev_small", DEV_SMALL, 15264), ("extra_train8", EXTRA_TRAIN8, 6226)],
)
def test_r38_paired_comparison(suite, cases, occupied):
    report = read_evidence("R38_COMPARISON")
    assert report["forecast_order"] == ["ridge", "hold"]
    study = report[suite]
    rows = study["cases"]
    assert tuple(r["case"] for r in rows) == cases
    assert sum(r["occupied_steps"] for r in rows) == occupied

    for row in rows:
        arms = row["arms"]
        assert set(arms) == {"M46", "R38", "HOLD"}
        for name, arm in arms.items():
            loss, *parts = arm["metrics"]
            assert arm["guarded"] == 0 and len(parts) == 3
            assert math.isclose(loss, sum(parts), abs_tol=1e-8)
            assert len(bytes.fromhex(arm["actions"])) == 32
            if name != "M46":
                delta = [v - b for v, b in zip(arm["metrics"], arms["M46"]["metrics"], strict=True)]
                assert delta == arm["delta_vs_m46"]
                assert arm["within_limits"] == (delta[0] <= 1e-7 and delta[1] <= 1e-6)

    for name in ("M46", "R38", "HOLD"):
        avg = mean(row["arms"][name]["metrics"][0] for row in rows)
        assert avg == study["mean_loss"][name]
        assert study["reduction_pct"][name] == pytest.approx(100 * (1 - avg / study["mean_loss"]["M46"]))
    assert study["r38_passed"] and study["reduction_pct"]["R38"] >= 0.1
    assert all(r["arms"]["R38"]["within_limits"] for r in rows)

    for summary_key, row_key in (("pooled", "forecast"), ("last_hour", "last_hour")):
        counts = [r[row_key]["n"] for r in rows]
        assert sum(counts) == study[summary_key]["n"]
        for i in (0, 1):
            assert sum(r[row_key]["threshold_errors"][i] for r in rows) == study[summary_key]["threshold_errors"][i]
            for metric, power in (("mae", 1), ("rmse", 2)):
                total = sum((r[row_key][metric][i] ** power) * r[row_key]["n"] for r in rows)
                assert (total / sum(counts)) ** (1 / power) == pytest.approx(study[summary_key][metric][i])


def test_r38_denver_is_sole_disagreement_with_hold():
    rows = read_evidence("R38_COMPARISON")["dev_small"]["cases"]
    denver = read_evidence("R38_DENVER")
    changed = [r for r in rows if r["arms"]["R38"]["actions"] != r["arms"]["HOLD"]["actions"]]
    assert [r["case"] for r in changed] == [denver["case"]] == [DEV_SMALL[1]]
    assert sum(r["discordant_votes"] for r in rows) == 1
    assert all(ridge < 0.5 < hold for _, _, hold, ridge, *_ in denver["m46_replay"])
    step = next(s for s in denver["after_step"] if s["index"] == denver["decision_index"])
    assert (step["R38"]["ahu_on"], step["HOLD"]["ahu_on"]) == (9, 0)


def test_r41_results_forecast_pooling_and_cooling_ablations():
    report = read_evidence("R41_RESULTS")
    cases = report["cases"]
    for arm, loss in report["mean_loss"].items():
        assert mean(c["arms"][arm]["values"][0] for c in cases) == loss
    assert pool_r41_forecasts([c["arms"]["R41"]["forecast"] for c in cases]) == report["forecast"]
    for bad_count in (float("nan"), -1, True, 1.5):
        broken = [dict(cases[0]["arms"]["R41"]["forecast"], ml_scored_zone_steps=bad_count)]
        with pytest.raises(ValueError, match="sample count"):
            pool_r41_forecasts(broken)
        broken_trans = [dict(cases[0]["arms"]["R41"]["forecast"], ml_transient_zone_steps=bad_count)]
        with pytest.raises(ValueError, match="sample count"):
            pool_r41_forecasts(broken_trans)
    exceed = [dict(
        cases[0]["arms"]["R41"]["forecast"],
        ml_transient_zone_steps=cases[0]["arms"]["R41"]["forecast"]["ml_scored_zone_steps"] + 1,
    )]
    with pytest.raises(ValueError, match="transient count"):
        pool_r41_forecasts(exceed)

    phoenix = read_evidence("R41_PHOENIX")
    by_case = {c["case"]: c["arms"] for c in cases}
    assert phoenix["actions"] == by_case[phoenix["case"]]["R41"]["actions"]
    assert phoenix["physics_actions"] == by_case[phoenix["case"]]["PHYS"]["actions"]

    for case, variants in read_evidence("R41_COOLING").items():
        assert set(variants) == {"no_residual", "no_quantile", "neither"}
        for variant in variants.values():
            assert variant["steps"] == 8640 and variant["guarded"] == 0
            orig = by_case[case]["R41"]["values"]
            assert [a - b for a, b in zip(orig, variant["values"], strict=True)] == variant["R41_minus"]


def test_r42_results_and_gate_rejection():
    report = read_evidence("R42_RESULTS")
    cases = report["cases"]
    assert report["steps_per_run"] == 8640
    assert report["gate_passed"] is False
    for case in cases:
        selected = case["arms"]["R42"]
        assert selected["decision"]["trust_labels"] == 8638
        for ref in ("M50", "R41", "R04"):
            a, b = selected["values"], case["arms"][ref]["values"]
            assert case["R42_minus"][ref] == [x - y for x, y in zip(a, b, strict=True)]
    for key, value in summarize_r42_gate(cases).items():
        assert report[key] == value

    # Gate rejects ties, NaN components, and missing cases.
    synthetic = [
        {
            "case": c,
            "arms": {
                arm: {"values": [loss, 0.01, 0.01, loss - 0.02], "guarded": 0}
                for arm, loss in (("R04", 0.05), ("M50", 0.04), ("R41", 0.03), ("R42", 0.04))
            },
        }
        for c in DEV_SMALL
    ]
    assert not summarize_r42_gate(synthetic)["gate_passed"]
    with pytest.raises(ValueError, match="non-finite"):
        broken = [dict(c, arms={k: dict(v, values=list(v["values"])) for k, v in c["arms"].items()}) for c in synthetic]
        broken[0]["arms"]["R42"]["values"][1] = float("nan")
        summarize_r42_gate(broken)
    with pytest.raises(ValueError):
        summarize_r42_gate(synthetic[:-1])


def test_replay_reference_lookup_flags_missing_combinations():
    from team_tools.replay import _reference_row

    assert _reference_row("R38", DEV_SMALL[0]) is not None
    assert _reference_row("R42", DEV_SMALL[0]) is not None
    assert _reference_row("R41", EXTRA_TRAIN8[0]) is None
    assert _reference_row("R42", EXTRA_TRAIN8[0]) is None
