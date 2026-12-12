import pytest
from team_tools.audit_r28 import screen, core


def test_mean_does_not_override_case_or_missing_controls():
    d = dict(occupancy_guarded_steps=0, protected_zone_steps=1)
    rows = [dict(scenario=s, baseline=dict(loss=1., diagnostics=d),
                 candidate=dict(loss=y, diagnostics=d), delta_loss=y-1,
                 delta_weighted_comfort_loss=0.)
            for s, y in zip(core.ROSTER[1:3], [.95, 1.001])]
    assert screen(rows)["gates"]["mean_gain"]
    assert screen(rows)["decision"] == "STOP_R28"
    with pytest.raises(ValueError):
        screen(rows[:1])
