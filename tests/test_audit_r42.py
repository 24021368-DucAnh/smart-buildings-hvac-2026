"""Frozen per-case limits cannot be traded for a better overall average."""
import pytest

from team_tools.audit_r42 import summarize
from team_tools.run_nmindui_pressure import ROSTER


def trial():
    return [dict(case=case, arms={
        key: dict(values=[loss, .01, .01, loss-.02], guarded=0)
        for key, loss in (('R04', .05), ('M50', .04), ('R41', .03), ('R42', .035))
    }) for case in ROSTER]


def test_gate_checks_each_reference_and_rejects_ties():
    cases = trial()
    assert summarize(cases)['gate_passed']
    for c in cases:
        c['arms']['R42']['values'] = c['arms']['M50']['values'].copy()
    assert not summarize(cases)['gate_passed']
    cases = trial()
    cases[0]['arms']['R04']['values'][1] = .009998
    cases[0]["arms"]["R04"]["values"][2] += .000002
    assert not summarize(cases)['gate_passed']
    cases = trial()
    cases[1]['arms']['R42']['values'][0] = .040001
    cases[1]["arms"]["R42"]["values"][2] += .005001
    assert not summarize(cases)['gate_passed']
    with pytest.raises(ValueError):
        summarize(cases[:-1])
    cases = trial()
    cases[3]['arms']['M50']['guarded'] = 1
    with pytest.raises(ValueError):
        summarize(cases)


def test_incomplete_logging_is_rejected(tmp_path):
    from team_tools.audit_r42 import aggregate

    with pytest.raises(FileNotFoundError):
        aggregate(tmp_path)


def test_published_trial_matches_source_and_gate():
    import json
    from team_tools.audit_r42 import ROOT, expected_inputs

    report = json.loads((ROOT / "evidence/R42_RESULTS.json").read_bytes())
    cases = report['cases']
    assert report['steps_per_run'] == 8640
    assert len({a['revision'] for c in cases for a in c['arms'].values()}) == 1
    for i, c in enumerate(cases):
        assert c['source'] == expected_inputs(i)
        assert 0 < c['occupied'] <= 8640
        selected = c['arms']['R42']
        assert selected['decision']['trust_labels'] == 8638
        for ref in ('M50', 'R41', 'R04'):
            a, b = selected['values'], c['arms'][ref]['values']
            assert c['R42_minus'][ref] == [x-y for x, y in zip(a, b, strict=True)]
    for key, value in summarize(cases).items():
        assert report[key] == value


def test_portable_pin_names_reject_collisions():
    from team_tools.audit_r42 import portable_pins

    assert portable_pins({r"R42\summary.json": "abc"}) == {"R42/summary.json": "abc"}
    with pytest.raises(ValueError):
        portable_pins({r"R42\summary.json": "abc", "R42/summary.json": "abc"})
