import copy
import json

import pytest

from team_tools.benchmark import BenchmarkError
from team_tools.stage1_benchmark import verify_stage1_source, paired_comparison, components, verify_published_row


PIN = {"smart_buildings/evaluate.py": "a" * 64, "team/policy/member_a_policy.py": "b" * 64}
INPUTS = {"smart_buildings/training_scenarios/b/w/config.gin": "c" * 64,
          "smart_buildings/weather/csv/w.csv": "f" * 64}


def receipt():
    return dict(source_guard="before_after_sha256_v1", workers=1,
                numeric_sources_sha256={**PIN, **{"C:/old/" + k: v for k, v in INPUTS.items()}},
                evaluator_bootstrap="exact pinned bootstrap", commit_sha="d" * 40)


def test_equivalent_producer_heads_are_preserved():
    a = receipt()
    b = copy.deepcopy(a)
    b["commit_sha"] = "e" * 40
    for r in (a, b):
        original = copy.deepcopy(r)
        verify_stage1_source(r, PIN, "exact pinned bootstrap", b"loader\n", b"loader\r\n", INPUTS)
        assert r == original


@pytest.mark.parametrize("problem", ["wrong_pin", "missing_pin", "extra_source", "bootstrap", "guard", "workers", "loader"])
def test_rejects_effective_source_mismatch(problem):
    r = receipt()
    actual = b"loader\n"
    if problem == "wrong_pin": r["numeric_sources_sha256"]["smart_buildings/evaluate.py"] = "f" * 64
    if problem == "missing_pin": del r["numeric_sources_sha256"]["smart_buildings/evaluate.py"]
    if problem == "extra_source": r["numeric_sources_sha256"]["team/policy/extra.py"] = "f" * 64
    if problem == "bootstrap": r["evaluator_bootstrap"] += "\n# alternate policy"
    if problem == "guard": r.pop("source_guard")
    if problem == "workers": r["workers"] = 2
    if problem == "loader": actual = b"different loader\n"
    with pytest.raises(BenchmarkError):
        verify_stage1_source(r, PIN, "exact pinned bootstrap", b"loader\n", actual, INPUTS)


@pytest.mark.parametrize('problem', ['weather_changed', 'weather_missing', 'extra_input', 'relative_alias', 'duplicate_alias'])
def test_actual_scenario_weather_inputs_are_exact(problem):
    r = receipt()
    pin = r['numeric_sources_sha256']
    key = 'C:/old/smart_buildings/weather/csv/w.csv'
    if problem == 'weather_changed': pin[key] = '0' * 64
    if problem == 'weather_missing': pin.pop(key)
    if problem == 'extra_input': pin['C:/old/smart_buildings/weather/csv/x.csv'] = 'f' * 64
    if problem == 'relative_alias': pin['relative/unknown.csv'] = 'f' * 64
    if problem == 'duplicate_alias': pin[key.replace('C:/old', 'D:/other')] = 'f' * 64
    with pytest.raises(BenchmarkError):
        verify_stage1_source(r, PIN, 'exact pinned bootstrap', b'loader', b'loader', INPUTS)


@pytest.mark.parametrize('field', ['experiment_id', 'scenario', 'policy', 'receipt_sha256', 'summary_sha256', 'summary_binding'])
def test_published_evidence_cannot_be_relabelled(field):
    old = dict(experiment_id='old', scenario='b/w', policy='member_a', receipt_sha256='a' * 64,
               summary_sha256='b' * 64, summary_binding='observed_at_assembly_legacy')
    verify_published_row(old, old)
    changed = {**old, field: 'different'}
    with pytest.raises(BenchmarkError): verify_published_row(changed, old)


def test_paired_comparison_counts_regressions_and_preserves_components():
    candidate = [{"scenario": "b/w", "loss": .2}, {"scenario": "c/w", "loss": .5}]
    baseline = [{"scenario": "b/w", "loss": .4}, {"scenario": "c/w", "loss": .4}]
    result = paired_comparison(candidate, baseline)
    assert result["mean_delta"] == pytest.approx(-.05)
    assert result["wins"] == 1 and result["regressions"] == ["c/w"]
    assert result["worst_case_loss"] == .5


@pytest.mark.parametrize("problem", ["missing", "extra", "duplicate", "nan"])
def test_pairing_requires_exact_finite_cases(problem):
    a = [{"scenario": "b/w", "loss": .2}]
    b = [{"scenario": "b/w", "loss": .3}]
    if problem == "missing": b = []
    if problem == "extra": b += [{"scenario": "c/w", "loss": .3}]
    if problem == "duplicate": a += a
    if problem == "nan": a[0]["loss"] = float("nan")
    with pytest.raises(BenchmarkError): paired_comparison(a, b)


def test_signed_productivity_is_added_in_official_reward(tmp_path):
    path = tmp_path / 'results/b/w/member_a/summary.json'
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(dict(total_normalized_productivity_regret=-100.,
        total_normalized_energy_cost=20., total_normalized_carbon_emission=30.,
        productivity_weight=.6, energy_weight=.2, carbon_weight=.2)))
    row = dict(scenario='b/w', policy='member_a', total_reward=-70.)
    assert components(tmp_path, row)['total_normalized_productivity_regret'] == -100.


def test_reward_components_use_weight_sum(tmp_path):
    path = tmp_path / 'results/b/w/member_a/summary.json'
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(dict(total_normalized_productivity_regret=-100.,
        total_normalized_energy_cost=20., total_normalized_carbon_emission=30.,
        productivity_weight=3., energy_weight=1., carbon_weight=1.)))
    assert components(tmp_path, dict(scenario='b/w', policy='member_a', total_reward=-70.))
