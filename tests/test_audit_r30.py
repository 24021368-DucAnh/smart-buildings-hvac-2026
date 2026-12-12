"""R30 sensitivity checks. Team 3, AI-assisted."""
from datetime import datetime, timedelta

import pytest

from team_tools.audit_r30 import sensitivity


def arm(values):
    start = datetime(2026, 1, 1)
    return {start + timedelta(minutes=5*i): ((), {"loss": value})
            for i, value in enumerate(values)}


def test_partial_day_does_not_count_as_a_win():
    base = arm([3]*288 + [1]*288 + [100]*10)
    result = sensitivity(base, arm([2]*len(base)))
    assert result == dict(all_gain=980, complete_gain=0, full_days=2,
                          complete_without_best=-288, wins=1, losses=1)


def test_misaligned_days():
    with pytest.raises(ValueError, match="misaligned"):
        sensitivity(arm([1]*576), arm([1]*575))


def test_no_full_day_after_exclusion():
    with pytest.raises(ValueError, match="too few"):
        sensitivity(arm([1]*575), arm([1]*575))


def test_no_change():
    base = arm([1]*576)
    result = sensitivity(base, base)
    assert result["complete_without_best"] == result["wins"] == result["losses"] == 0
