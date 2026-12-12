"""Offline tests for diagnostic timing and headcount checks."""
from datetime import datetime
import pytest
from team_tools.audit_r27_phases import afternoon, phase_contrast, peak_risk


def test_only_building_occupied_afternoons_count(tmp_path):
    path = tmp_path/"series.csv"
    cases = [(12, 1, 291), (13, 0, 290), (14, 3, 291), (15, 1, 301), (19, 1, 291)]
    rows = {datetime(2023, 1, 1, h): ((n, 280), {"comfort": .25}) for h, n, _ in cases}
    path.write_text("timestamp,occupancy,zone_0_temp\n" + "".join(
        f"2023-01-01T{h}:00:00,{n},{t}\n" for h, n, t in cases), encoding="utf8")
    day = afternoon(path, rows)["2023-01-01"]
    assert day["cold_ticks"] == day["hot_ticks"] == 1
    assert day["comfort"] == .5 and day["lowest_K"] == 291
    with pytest.raises(ValueError):
        afternoon(path, dict(list(rows.items())[1:]))


def test_peak_uses_largest_absolute_change():
    a = {"a": {"comfort": .4}, "b": {"comfort": .2}}
    b = {"a": {"comfort": .1}, "b": {"comfort": .4}}
    assert peak_risk(a, b)["day"] == "a"
    assert peak_risk(a, b)["delta_all"] == pytest.approx(-.1)
    with pytest.raises(ValueError):
        peak_risk(a, {})


def test_closing_uses_observed_commands():
    t = datetime(2023, 1, 1, 19)
    a = {t: ((0, 290), {"ahu_on": 3})}
    b = {t: ((0, 290), {"ahu_on": 0})}
    assert phase_contrast(a, b)["fewer_closing_commands"]
    assert not phase_contrast(b, a)["fewer_closing_commands"]
    with pytest.raises(ValueError):
        phase_contrast(a, {t: ((1, 290), {"ahu_on": 0})})
