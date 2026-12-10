"""Submission notebook shape, source integrity and policy parity."""

import hashlib
import json
import sys
from types import ModuleType, SimpleNamespace

import numpy as np
import pytest

from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _build_notebook(output, **kwargs):
    manifest = builder.build(output, **kwargs)
    raw = (output / manifest["notebook"]).read_bytes()
    return manifest, raw, json.loads(raw)


def test_embedded_code_compiles_and_source_hashes_match(tmp_path):
    manifest, raw, notebook = _build_notebook(tmp_path / "milestone")
    assert manifest["status"] == "PREPARED_NOT_KAGGLE_VERIFIED"
    assert manifest["kaggle_score"] is None
    assert manifest["notebook_sha256"] == _sha256(raw)
    assert notebook["metadata"]["team3"]["control_sha256"] == manifest["control_sha256"]
    kaggle = notebook["metadata"]["kaggle"]
    assert kaggle["accelerator"] == "none"
    assert kaggle["isInternetEnabled"] is False
    assert kaggle["isGpuEnabled"] is False
    assert kaggle["dataSources"] == [{"sourceType": "competition", "sourceId": 157303}]
    cells = {}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            text = "".join(cell["source"])
            assert cell["outputs"] == [] and cell["execution_count"] is None
            compile(text, cell["id"], "exec")
            cells[cell["id"]] = text
    for record in manifest["sources"]:
        source = (builder.ROOT / record["path"]).read_bytes()
        assert record["original_sha256"] == _sha256(source)
        expected = source.decode("utf-8").replace("\r\n", "\n")
        assert record["canonical_original_sha256"] == _sha256(expected.encode("utf-8"))
        for import_line in record["removed_imports"]:
            assert expected.splitlines().count(import_line) == 1
            expected = expected.replace(import_line + "\n", "")
        assert cells[record["cell_id"]] == expected
        assert record["embedded_sha256"] == _sha256(expected.encode("utf-8"))

    template_raw = (builder.ROOT / builder.TEMPLATE).read_bytes()
    template = json.loads(template_raw)
    assert manifest["r01_template"]["original_sha256"] == _sha256(template_raw)
    assert cells["bootstrap"] == "".join(template["cells"][1]["source"])
    assert cells["official-server"] == "".join(template["cells"][4]["source"]).replace(
        "SubmissionPolicy(Team3HeatBalancePolicy,", "SubmissionPolicy(Team3FlowPreservingPressurePolicy,",
    )
    control_bytes = (json.dumps(list(cells.values()), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    assert manifest["control_sha256"] == _sha256(control_bytes)


def test_nbformat_schema(tmp_path):
    nbformat = pytest.importorskip("nbformat")
    _, raw, _ = _build_notebook(tmp_path / "schema")
    notebook = nbformat.reads(raw.decode("utf-8"), as_version=4)
    nbformat.validate(notebook)
    assert (notebook.nbformat, notebook.nbformat_minor) == (4, 5)


def test_documentation_only_snapshot_retains_control_hash_and_refuses_overwrite(tmp_path):
    first = builder.build(tmp_path / "first", note="Initial package")
    next_snapshot = builder.build(
        tmp_path / "next", milestone="R04_M02_20261211", note="Documentation reviewed",
    )
    assert next_snapshot["notebook"] == "Team3_R04_M02_20261211.ipynb"
    assert next_snapshot["control_sha256"] == first["control_sha256"]
    assert next_snapshot["notebook_sha256"] != first["notebook_sha256"]
    with pytest.raises(FileExistsError):
        builder.build(tmp_path / "first")
    assert _sha256((tmp_path / "first" / first["notebook"]).read_bytes()) == first["notebook_sha256"]


def test_git_provenance_records_head_and_scopes_dirty_check(tmp_path, monkeypatch):
    commands = []

    def fake_git(args, *, cwd, text):
        assert cwd == builder.ROOT
        assert text is True
        commands.append(args)
        if args[2] == "rev-parse":
            return "a" * 40 + "\n"
        return " M team/research/nmindui_20261209/pressure_trim.py\n"

    monkeypatch.setattr(builder.subprocess, "check_output", fake_git)
    manifest, _, notebook = _build_notebook(tmp_path / "dirty")
    assert commands == [
        ("git", "--no-optional-locks", "rev-parse", "--verify", "HEAD"),
        (
            "git", "--no-optional-locks", "status", "--porcelain=v1",
            "--untracked-files=all", "--",
            "team/research/nmindui_20261209/nmindui_original.py",
            "team/research/nmindui_20261209/policy.py",
            "team/research/nmindui_20261209/pressure_trim.py",
        ),
    ]
    assert manifest["source_git_head"] == "a" * 40
    assert manifest["numerical_source_dirty"] is True
    assert notebook["metadata"]["team3"]["source_git_head"] == manifest["source_git_head"]
    assert notebook["metadata"]["team3"]["numerical_source_dirty"] is True


def test_duplicate_relative_import_fails_closed(tmp_path, monkeypatch):
    filename = "policy.py"
    import_line = "from .nmindui_original import HeatBalanceDispatchPolicy"
    (tmp_path / filename).write_text((import_line + "\n") * 2, encoding="utf-8")
    monkeypatch.setattr(builder, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="exactly one import line"):
        builder._embed_policy(tmp_path / filename, import_line)


def test_submission_adapter_matches_r04_action_reset_and_fallback(tmp_path, monkeypatch):
    _, _, notebook = _build_notebook(tmp_path / "adapter")
    calls = []

    class FakePolicy:
        pass

    class FakeServer:
        def __init__(self, policy_class):
            self.policy_class = policy_class

        def run(self, *, competition_data_folder):
            calls.append((self.policy_class, competition_data_folder))

    package = ModuleType("kaggle_evaluation")
    package.smart_buildings_inference_server = SimpleNamespace(
        Policy=FakePolicy, SmartBuildingsInferenceServer=FakeServer,
    )
    monkeypatch.setitem(sys.modules, "kaggle_evaluation", package)
    data_root = tmp_path / "competition"
    namespace = {"DATA_ROOT": data_root}
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code" and cell["id"] != "bootstrap":
            exec(compile("".join(cell["source"]), cell["id"], "exec"), namespace)
    assert calls == [(namespace["SubmissionPolicy"], str(data_root))]
    assert issubclass(calls[0][0], FakePolicy)

    meta, observation, _ = _layout([[1, 3, 4], [2, 5]], different_normalizers=True)
    submitted = calls[0][0](meta, None)
    repo = Team3FlowPreservingPressurePolicy(meta)
    for policy in (submitted, repo):
        policy.grid_p.fill(800.0)

    def assert_same_action(reading):
        actual = submitted.get_action(reading)
        expected = repo.get_action(reading)
        assert set(actual) == set(expected)
        for key in expected:
            assert actual[key].dtype == expected[key].dtype
            np.testing.assert_array_equal(actual[key], expected[key])

    assert_same_action(observation)
    assert submitted.experiment_diagnostics()["trimmed_plans"] > 0
    bad = np.array([], dtype=np.float32)
    assert_same_action(bad)
    for policy in (submitted, repo):
        policy.reset()
        policy.grid_p.fill(800.0)
    assert_same_action(bad)
    assert_same_action(observation)
