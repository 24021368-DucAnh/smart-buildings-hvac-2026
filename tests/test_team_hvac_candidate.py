"""Regression checks for the isolated joint research candidate."""

import numpy as np
import pytest

from team_tools.team_hvac_candidate import COMPOSER, composer_source, TeamHVACResearchPolicy


def test_all_research_changes_off_match_original(case):
    meta, spec, observations = case
    baseline = composer_source().ComposerV3Policy(meta, spec)
    trial = TeamHVACResearchPolicy(meta, spec)
    for obs in observations:
        actual, expected = trial.get_action(obs), baseline.get_action(obs)
        assert all(actual[k].tobytes() == expected[k].tobytes() for k in actual)


def test_persistent_cold_can_activate_ahu_with_only_mild_competing_cooling(case):
    meta, spec, _ = case
    trial = TeamHVACResearchPolicy(meta, spec, persistent_cold_b=True)
    obs = np.array([0, -1, 0, 1, 1, 0, 270, -1.06, .48, .54,
                    294, 297, 294, 297, 294, 297], dtype=np.float32)
    assert trial.get_action(obs)["discrete_action"][0] == 0
    assert trial.get_action(obs)["discrete_action"][0] == 1
    trial.reset()
    assert trial.get_action(obs)["discrete_action"][0] == 0
    obs[9] = .8
    for _ in range(3):
        assert trial.get_action(obs)["discrete_action"][0] == 0


def test_pressure_relief_requires_persistence_and_preserves_other_commands(case):
    meta, spec, _ = case
    original = TeamHVACResearchPolicy(meta, spec)
    trial = TeamHVACResearchPolicy(meta, spec, heat_pressure_c=True)
    obs = np.array([0, -1, 0, 1, 1, 0, 270, -2, -2, -2,
                    294, 297, 294, 297, 294, 297], dtype=np.float32)
    for step in range(2):
        old, new = original.get_action(obs), trial.get_action(obs)
        assert np.array_equal(old["discrete_action"], new["discrete_action"])
        difference = new["continuous_action"] - old["continuous_action"]
        if step == 0:
            assert not np.any(difference)
        else:
            assert list(np.flatnonzero(difference)) == [1]
            assert 0 < difference[1] <= .240001


@pytest.fixture
def case(monkeypatch):
    # Use the synthetic metadata already tested against the pinned ComposerV3.
    from importlib.util import spec_from_file_location, module_from_spec

    source = composer_source()
    monkeypatch.syspath_prepend(str(COMPOSER.parent))
    spec = spec_from_file_location("composer_fixture", source.__file__.replace(
        "composer_v3_policy.py", "test_composer_v3.py"))
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    meta, actions = module._make_synthetic_building()
    return meta, actions, [module._make_obs(temps)
                           for temps in ([283, 295, 298], [295, 295, 300]) * 4]
