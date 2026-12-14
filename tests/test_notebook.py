"""Verify the standalone Kaggle R38 notebook matches team/hvac sources and executes identically."""

import json
import sys
from types import SimpleNamespace

from conftest import assert_equal_actions, closing_obs
from team.hvac import HourlyHeatPolicy
from team_tools.package_notebook import NOTEBOOK_PATH, ROOT, sha256, verify_notebook


def test_only_r38_notebook_is_shipped_and_matches_sources():
    assert [p.name for p in (ROOT / "notebook").glob("*.ipynb")] == [NOTEBOOK_PATH.name]
    manifest, file_sha = verify_notebook()
    assert manifest["selected_policy"] == "HourlyHeatPolicy"
    assert len(file_sha) == 64

    nb = json.loads(NOTEBOOK_PATH.read_bytes())
    assert not nb["metadata"]["kaggle"]["isInternetEnabled"]
    assert not nb["metadata"]["kaggle"]["isGpuEnabled"]

    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    for cell, spec in zip(code_cells[1:-1], manifest["sources"], strict=True):
        assert cell["id"] == spec["cell_id"]
        raw = (ROOT / spec["path"]).read_bytes()
        assert sha256(raw) == spec["original_sha256"]
        embedded = "".join(cell["source"])
        assert sha256(embedded.encode("utf-8")) == spec["embedded_sha256"]


def test_embedded_notebook_actions_match_local_policy_exactly(monkeypatch):
    nb = json.loads(NOTEBOOK_PATH.read_bytes())
    scope = {"DATA_ROOT": "stub"}

    class StubServer:
        def __init__(self, policy_cls):
            self.policy_cls = policy_cls

        def run(self, competition_data_folder):
            assert competition_data_folder == "stub"
            scope["SubmissionPolicy"] = self.policy_cls

    stub = SimpleNamespace(
        Policy=type("Policy", (), {}),
        SmartBuildingsInferenceServer=StubServer,
    )
    monkeypatch.setitem(
        sys.modules,
        "kaggle_evaluation",
        SimpleNamespace(smart_buildings_inference_server=stub),
    )

    # Execute controller + server cells (skip bootstrap which looks for /kaggle/input).
    for cell in nb["cells"][2:-1]:
        exec("".join(cell["source"]), scope)

    meta, _ = closing_obs(10)
    embedded, local = scope["SubmissionPolicy"](meta), HourlyHeatPolicy(meta)
    for temp in (289.0, 300.0):
        embedded.reset()
        local.reset()
        for minute in range(600, 0, -5):
            obs = closing_obs(minute)[1]
            obs[:3] = temp
            assert_equal_actions(embedded.get_action(obs), local.get_action(obs))
        assert embedded.predictor.scores == local.predictor.scores
        assert embedded.experiment_diagnostics() == local.experiment_diagnostics()
        if temp == 289.0:
            assert embedded.closing_steps == 1
