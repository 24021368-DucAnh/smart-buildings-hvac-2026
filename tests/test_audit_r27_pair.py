"""Boundary timestamps and prospective screen checks for R27."""
from datetime import datetime

from team_tools.audit_r27_pair import gates, partition


def test_no_double_counting_of_closing_interval():
    rows = {datetime(2023, 1, 2, h, m): ((), {"loss": loss})
            for h, m, loss in [(18, 50, 1), (18, 55, 2), (19, 0, 4), (19, 5, 8),
                               (2, 55, 16), (3, 0, 32), (8, 55, 64), (9, 0, 128)]}
    result = partition(rows)
    assert {s: v["loss"] for s, v in result.items()} == {
        "day": 129, "last_before_close": 2, "close": 4, "night": 24, "morning": 96}


def test_counters_alone_do_not_prove_fewer_closing_commands():
    base = dict(loss=1., weighted_comfort_loss=0.,
                diagnostics={"occupancy_guarded_steps": 0})
    test = dict(loss=.998, weighted_comfort_loss=1e-6,
                diagnostics={"occupancy_guarded_steps": 0, "closing_steps": 1})
    periods = {"close": {"ahu_on": -1}}
    assert all(gates(base, test, periods).values())
    assert not all(gates(base, test, {"close": {"ahu_on": 0}}).values())
    assert not all(gates(base, dict(test, weighted_comfort_loss=1.1e-6), periods).values())
    assert not all(gates(base, dict(test, loss=.9999), periods).values())
