"""Cross-check the archived experiment and the files delivered for M50."""
import hashlib
import json
import shutil

import pytest

from team_tools import m50
from team_tools import run_r30_comparison as trial


def test_release_evidence():
    folder = m50.ROOT/"evidence"
    raw = (folder/"R30_COMPARISON.json").read_bytes()
    report = json.loads(raw)
    phases = json.loads((folder/"R30_PHASES.json").read_bytes())
    manifest = json.loads((folder/"M50.manifest.json").read_bytes())
    assert hashlib.sha256(raw).hexdigest() == phases["comparison_sha256"]
    assert phases["source"] == report["source_sha"] == manifest["source_git_head"]
    assert report["status"] == "VERIFIED_FULL_SUITE_ASSEMBLY"
    assert report["steps"] == 8640
    assert set(report["metrics"]) == set(trial.core.ROSTER)
    rows = {(case, p): values for case, arms in report["metrics"].items()
            for p, values in arms.items()}
    assert len(rows) == len(report["pins"]) == 25
    assert {v["experiment_id"] for v in rows.values()} == set(report["pins"])
    for p in trial.POLICIES:
        losses = []
        for case in trial.core.ROSTER:
            row = rows[case, p]
            assert row["diagnostics"]["occupancy_guarded_steps"] == 0
            assert row["loss"] == pytest.approx(-row["total_reward"]/8640, abs=1e-12)
            losses.append(row["loss"])
        assert sum(losses)/len(losses) == pytest.approx(report["means"][p], abs=1e-12)
    contrasts = [trial.contrast(rows, p) for p in trial.POLICIES[:-1]]
    assert contrasts == report["contrasts"]
    assert trial.decision(contrasts) == report["recommendation"] == "KEEP_R04"


def test_changed_controller_is_rejected(tmp_path):
    manifest, _ = m50.rebuild()
    paths = ["team_tools/m50_assets/layout.json", "evidence/M50.manifest.json"]
    for path in paths + [s["path"] for s in manifest["sources"]]:
        target = tmp_path/path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(m50.ROOT/path, target)
    with target.open("a", encoding="utf8") as stream:
        stream.write("\n# changed\n")
    with pytest.raises(ValueError, match="heated_release.py"):
        m50.rebuild(tmp_path)
