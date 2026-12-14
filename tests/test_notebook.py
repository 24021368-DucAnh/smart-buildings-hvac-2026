"""Verify the standalone Kaggle R38 notebook structure and exact action equivalence with team/hvac."""

import json
import re
import sys
from types import SimpleNamespace

import numpy as np

from conftest import assert_equal_actions, closing_obs
from team.hvac import HourlyHeatPolicy
from team_tools.package_notebook import NOTEBOOK_PATH, ROOT, UPSTREAM_PATH, sha256, verify_notebook


def test_only_r38_notebook_is_shipped_and_matches_sources():
    assert [p.name for p in (ROOT / "notebook").glob("*.ipynb")] == [NOTEBOOK_PATH.name]
    manifest, file_sha = verify_notebook()
    assert manifest["selected_policy"] == "HourlyHeatPolicy"
    assert len(file_sha) == 64
    assert manifest["upstream_sha256"] == sha256((ROOT / UPSTREAM_PATH).read_bytes())
    assert manifest["code_line_counts"] == {
        "bootstrap": 17,
        "upstream": 581,
        "dispatch": 400,
        "heat-forecast": 106,
        "official-server": 10,
    }

    nb = json.loads(NOTEBOOK_PATH.read_bytes())
    assert NOTEBOOK_PATH.name == "R38_HourlyHeat.ipynb"
    assert not re.search(r"(?i)(?:team|group|nhóm|nhom)[ _-]*\d", json.dumps(nb, ensure_ascii=False))
    assert not nb["metadata"]["kaggle"]["isInternetEnabled"]
    assert not nb["metadata"]["kaggle"]["isGpuEnabled"]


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

    # Execute controller + server code cells (skip bootstrap which looks for /kaggle/input).
    code_cells = [cell for cell in nb["cells"] if cell["cell_type"] == "code"]
    for cell in code_cells[1:]:
        exec("".join(cell["source"]), scope)

    meta, _ = closing_obs(10)
    embedded, local = scope["SubmissionPolicy"](meta), HourlyHeatPolicy(meta)
    for temp in (289.0, 300.0):
        embedded.reset()
        local.reset()
        last_action = None
        for minute in range(600, 0, -5):
            obs = closing_obs(minute)[1]
            obs[:3] = temp
            emb_action = embedded.get_action(obs)
            loc_action = local.get_action(obs)
            assert_equal_actions(emb_action, loc_action)
            last_action = emb_action
        assert embedded.predictor.labels == local.predictor.labels
        assert np.array_equal(embedded.predictor.theta, local.predictor.theta)
        assert np.array_equal(embedded.predictor.P, local.predictor.P)
        assert not embedded.stats.get("guarded_steps")
        if temp == 289.0:
            assert local.closing_steps == 1
            assert not last_action["discrete_action"].any()
