"""Offline tests for the R26 single-case screen."""
from datetime import datetime
import pytest

from team_tools.audit_r26_pair import compare, gates, phase


def test_local_period_edges_and_sign():
    assert [phase(h) for h in (2, 3, 6, 7, 9, 19)] == [
        '19-03', '03-06', '06-07', '07-09', '09-19', '19-03']
    t = datetime(2023, 1, 1, 6)
    a = {t: ((2, 275), dict(loss=1.25))}
    b = {t: ((2, 275), dict(loss=0.5))}
    assert compare(a, b) == {'06-07': {'loss': -0.75}}


@pytest.mark.parametrize('other', [(3, 275), (2, 277)])
def test_no_mismatched_context(other):
    t = datetime(2023, 1, 1, 6)
    with pytest.raises(ValueError, match='weather or occupancy'):
        compare({t: ((2, 275), {})}, {t: (other, {})})
    with pytest.raises(ValueError, match='timestamp'):
        compare({t: ((2, 275), {})}, {})


def test_screen_requires_both_activations_and_strict_comfort():
    base = dict(loss=1., weighted_comfort_loss=0.,
                diagnostics={'occupancy_guarded_steps': 0})
    test = dict(loss=.998, weighted_comfort_loss=1e-6, diagnostics={
        'occupancy_guarded_steps': 0, 'startup_deferred_ahu_steps': 1, 'feedback_vetoes': 1})
    assert all(gates(base, test).values())
    for key, value in [('loss', .9995), ('weighted_comfort_loss', 1.01e-6)]:
        assert not all(gates(base, {**test, key: value}).values())
    for k, v in test['diagnostics'].items():
        adjusted = {**test, 'diagnostics': {**test['diagnostics'], k: 1-v}}
        assert not all(gates(base, adjusted).values())
