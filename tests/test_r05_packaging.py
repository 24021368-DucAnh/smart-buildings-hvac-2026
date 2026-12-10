"""Packaging contracts for the experimental R05 candidate."""

import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import pytest

from team_tools import build_kaggle_r05_cpu as research
from team_tools import build_r04_milestone as milestone


R04 = "team3_flow_pressure_r04"
R05 = "team3_post_trim_rank_r05"
R04_CONTROL_SHA256 = "00b5286ab45d75d1660f14bde9698920aca121fccaacfcbfa770d5002cd7e687"
RANK_IMPORT = "from .pressure_trim import Team3FlowPreservingPressurePolicy, trim_pressure"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def code_cells(notebook):
    return {cell["id"]: "".join(cell["source"]) for cell in notebook["cells"]}


def test_milestone_preserves_r04_default_and_embeds_the_r05_chain(tmp_path):
    r04 = milestone.build(tmp_path / "r04")
    r05 = milestone.build(tmp_path / "r05", policy="r05")
    assert r04["selected_policy"] == "Team3FlowPreservingPressurePolicy"
    assert r04["control_sha256"] == R04_CONTROL_SHA256
    assert r05["selected_policy"] == "Team3PostTrimRankingPolicy"
    assert r05["status"] == "PREPARED_NOT_KAGGLE_VERIFIED"
    assert r05["dev_small_reference"]["status"] == "NOT_RUN"
    assert r05["kaggle_score"] is None
    assert [Path(record["path"]).name for record in r05["sources"]] == [
        "nmindui_original.py", "policy.py", "pressure_trim.py", "rank_trim.py",
    ]
    record = r05["sources"][-1]
    raw = (milestone.ROOT / record["path"]).read_bytes()
    assert record["original_sha256"] == digest(raw)
    assert record["removed_imports"] == [RANK_IMPORT]
    embedded = raw.decode("utf-8").replace("\r\n", "\n").replace(RANK_IMPORT + "\n", "", 1)
    assert record["embedded_sha256"] == digest(embedded.encode())
    notebook_bytes = (tmp_path / "r05" / r05["notebook"]).read_bytes()
    assert r05["notebook_sha256"] == digest(notebook_bytes)
    notebook = json.loads(notebook_bytes)
    cells = code_cells(notebook)
    assert cells[record["cell_id"]] == embedded
    template = json.loads((milestone.ROOT / milestone.TEMPLATE).read_bytes())
    adapter = "".join(template["cells"][4]["source"])
    assert cells["official-server"] == adapter.replace(
        "class SubmissionPolicy(Team3HeatBalancePolicy,",
        "class SubmissionPolicy(Team3PostTrimRankingPolicy,",
        1,
    )
    assert notebook["metadata"]["kaggle"]["isInternetEnabled"] is False
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            compile(cells[cell["id"]], cell["id"], "exec")


def test_research_archive_binds_exact_r05_inputs_and_runner(tmp_path):
    output = tmp_path / "research"
    manifest = research.build(output)
    assert manifest["status"] == "NOT_RUN_ON_KAGGLE"
    assert manifest["protocol"]["policies"] == (R04, R05)
    assert manifest["runner_module"] == "team_tools.run_nmindui_r05"
    source = output / "r05-source.zip.bin"
    assert digest(source.read_bytes()) == manifest["source_zip_sha256"]
    with ZipFile(source) as archive:
        for name, sha256 in manifest["r05_source_sha256"].items():
            assert digest(archive.read(name)) == sha256
        assert set(manifest["r05_source_sha256"]) == {
            "team_tools/run_nmindui_r05.py",
            "team/evaluate_nmindui_r05.py",
            "team/research/nmindui_20261209/rank_trim.py",
        }
    notebook = json.loads((output / manifest["notebook"]).read_bytes())
    cells = code_cells(notebook)
    assert notebook["metadata"]["kaggle"]["isInternetEnabled"] is True
    assert notebook["metadata"]["kaggle"]["accelerator"] == "none"
    assert '"team_tools.run_nmindui_r05"' in cells["helpers"]
    assert '"artifacts" / "nmindui-pressure"' in cells["helpers"]
    assert '"team_tools.run_nmindui_pressure"' not in cells["helpers"]
    assert '("r05-summary.json", "r05-results.zip")' in cells["run"]
    assert "Δ loss (R05 − R04)" in cells["results"]
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            compile(cells[cell["id"]], cell["id"], "exec")
    with pytest.raises(FileExistsError):
        research.build(output)


def test_r05_runner_and_evaluator_are_in_dirty_scope(tmp_path, monkeypatch):
    def fake_git(repo, *args):
        assert repo == tmp_path
        assert all(path in args for path in research.R05_SOURCES)
        return "?? team/evaluate_nmindui_r05.py\0"

    monkeypatch.setattr(research.r04, "git", fake_git)
    with pytest.raises(ValueError, match="clean numerical source"):
        research.require_clean_source(tmp_path)


@pytest.mark.parametrize(
    ("gates", "decision", "expected"),
    [
        ({"rank_change_activation": True}, "ELIGIBLE_FOR_REVIEW", "VERIFIED_FULL"),
        ({"rank_change_activation": False}, "KEEP_R04", "VERIFIED_FULL"),
        ({"rank_change_activation": False}, "ELIGIBLE_FOR_REVIEW", "FAILED_VALIDATION"),
        ({"rank_change_activation": 1}, "ELIGIBLE_FOR_REVIEW", "FAILED_VALIDATION"),
        ({}, "ELIGIBLE_FOR_REVIEW", "FAILED_VALIDATION"),
    ],
)
def test_full_summary_requires_rank_gate(tmp_path, gates, decision, expected):
    notebook = research.make_notebook({"source_sha": "frozen-source"})
    namespace = {}
    exec(code_cells(notebook)["helpers"], namespace)
    prefix = "r05-fixture"
    jobs = [
        {"id": f"{prefix}-{number:03}", "scenario": scenario, "policy": policy}
        for number, (scenario, policy) in enumerate(
            ((case, policy) for case in research.r04.ROSTER for policy in (R04, R05)), start=1,
        )
    ]
    means = {R04: 1.0, R05: 0.998}
    driver = {
        "status": "SUCCEEDED_FULL", "steps": 8640, "source_sha": "snapshot",
        "workers": 1, "retries": 0, "jobs_expected": jobs,
    }
    report = {
        "driver_status": "SUCCEEDED_FULL", "steps": 8640, "source_sha": "snapshot",
        "status": decision, "gates": gates, "mean_loss": means,
        "rows": [
            {"scenario": scenario, "baseline": {"loss": 1.0},
             "candidate": {"loss": 0.998}, "delta_loss": -0.002}
            for scenario in research.r04.ROSTER
        ],
    }
    index = {"attempts": [{**job, "status": "VERIFIED"} for job in jobs]}
    for name, data in (("driver", driver), ("report", report), ("index", index)):
        (tmp_path / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    summary = namespace["summarize"](
        tmp_path, {}, "snapshot", {}, "full", 8640, prefix, 1.0, "driver", None,
    )
    assert summary["status"] == expected
    if expected == "VERIFIED_FULL":
        assert summary["mean_loss"] == means
        assert summary["recommendation"] == decision
    else:
        assert summary["mean_loss"] is None
        assert summary["recommendation"] is None
