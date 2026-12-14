"""Check the published paired study without starting the simulator."""
import math
from statistics import mean

import pytest

from team_tools.measurements import read
from team_tools.run_batch import REPO_ROOT
from team_tools.run_nmindui_pressure import ROSTER

EVIDENCE = REPO_ROOT / "evidence"
EXTRA = ("building_train_8/fairbanks_8", "building_train_8/denver_6")


@pytest.mark.parametrize("suite,cases,occupied", [
    ("dev_small", ROSTER, 15264),
    ("extra_train8", EXTRA, 6226),
])
def test_paired_study(suite, cases, occupied):
    report = read(EVIDENCE / "R38_COMPARISON.json")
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
                delta = [v-b for v, b in zip(arm["metrics"], arms["M46"]["metrics"], strict=True)]
                assert delta == arm["delta_vs_m46"]
                assert arm["within_limits"] == (delta[0] <= 1e-7 and delta[1] <= 1e-6)
    for name in ("M46", "R38", "HOLD"):
        loss = mean(row["arms"][name]["metrics"][0] for row in rows)
        assert loss == study["mean_loss"][name]
        assert study["reduction_pct"][name] == pytest.approx(100*(1-loss/study["mean_loss"]["M46"]))
    assert study["r38_passed"] and study["reduction_pct"]["R38"] >= .1
    assert all(r["arms"]["R38"]["within_limits"] for r in rows)
    assert any(r["arms"]["R38"]["actions"] != r["arms"]["M46"]["actions"] for r in rows)
    for key, source in (("pooled", "forecast"), ("last_hour", "last_hour")):
        counts = [r[source]["n"] for r in rows]
        assert sum(counts) == study[key]["n"]
        for i in (0, 1):
            for metric, power in (("mae", 1), ("rmse", 2)):
                total = sum(r[source][metric][i]**power * r[source]["n"] for r in rows)
                assert (total/sum(counts))**(1/power) == pytest.approx(study[key][metric][i])


def test_denver_is_the_only_dev_disagreement_with_hold():
    rows = read(EVIDENCE / "R38_COMPARISON.json")["dev_small"]["cases"]
    denver = read(EVIDENCE / "R38_DENVER.json")
    changed = [r for r in rows if r["arms"]["R38"]["actions"] != r["arms"]["HOLD"]["actions"]]
    assert [r["case"] for r in changed] == [denver["case"]] == [ROSTER[1]]
    assert sum(r["discordant_votes"] for r in rows) == 1
    assert all(ridge < .5 < hold for _, _, hold, ridge, *_ in denver["m46_replay"])
    step, = [s for s in denver["after_step"] if s["index"] == denver["decision_index"]]
    assert (step["R38"]["ahu_on"], step["HOLD"]["ahu_on"]) == (9, 0)
