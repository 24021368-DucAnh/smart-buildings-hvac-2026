"""A large zone population must contribute more than a small one to forecast errors."""
import json
import math
import pytest
from team_tools import audit_r42, audit_thermal41
from team_tools.audit_thermal41 import pool, portable_pins
from team_tools.measurements import digest
from team_tools.run_nmindui_pressure import ROSTER


def scores(n, error, transient):
    data = dict(ml_scored_zone_steps=n, ml_transient_zone_steps=transient,
                ml_cov_plus=0.97, ml_cov_minus=0.93, ml_interval_coverage=0.9)
    for model in ('hold', 'physics', 'rls', 'mix'):
        for metric in ('mae', 'rmse'):
            data[f'ml_{metric}_{model}_K'] = error
        data[f'ml_transient_mae_{model}_K'] = error
    return data


def test_weighted_forecast():
    result = pool([scores(3, 1, 1), scores(1, 3, 1)])
    assert result['n'] == 4 and result['transient_n'] == 2
    assert result['mix']['mae_K'] == 1.5
    assert result['mix']['rmse_K'] == math.sqrt(3)
    assert result['physics']['transient_mae_K'] == 2
    assert result['ml_interval_coverage'] == 0.9
    with pytest.raises(ValueError, match='missing predictions'):
        pool([])


def test_portable_pins_normalizes_and_rejects_collisions():
    assert portable_pins is audit_r42.portable_pins
    assert portable_pins({r'R41\summary.json': 'abc'}) == {'R41/summary.json': 'abc'}
    with pytest.raises(ValueError, match='duplicate path'):
        portable_pins({r'R41\summary.json': 'abc', 'R41/summary.json': 'abc'})


def test_verify_accepts_windows_separator_pins(tmp_path, monkeypatch):
    src_root = tmp_path / 'src'
    src_file = src_root / 'sub' / 'file.txt'
    src_file.parent.mkdir(parents=True)
    src_file.write_text('pinned', encoding='utf-8')

    run_dir = tmp_path / 'runs' / 'R41-0'
    summary = run_dir / 'R41' / 'summary.json'
    summary.parent.mkdir(parents=True)
    summary.write_text('{}', encoding='utf-8')
    (run_dir / 'events.csv').write_text(
        '#deferrals,splits,precool,coast,ahu_on\n' + '0,0,0,0,0\n' * 8640,
        encoding='utf-8',
    )
    record = dict(
        arm='R41',
        case=ROSTER[0],
        steps=8640,
        revision='abc123',
        action_hash='0' * 64,
        wall=1.0,
        source={r'sub\file.txt': digest(src_file)},
        logs={r'R41\summary.json': digest(summary)},
        metrics=dict(
            loss=0.01,
            weighted_comfort_loss=0.001,
            weighted_cost_loss=0.006,
            weighted_carbon_loss=0.003,
            diagnostics=dict(
                occupancy_guarded_steps=0,
                closing_steps=0,
                ml_invalid_steps=0,
                coast_checks=0,
                coast_kept_ahus=0,
                coast_closed_ahus=0,
                ml_transitions=8638,
            ),
        ),
    )
    (run_dir / 'result.json').write_text(json.dumps(record), encoding='utf-8')
    monkeypatch.setattr(audit_thermal41, 'ROOT', src_root)
    monkeypatch.setattr(audit_thermal41, 'series', lambda *_: ({}, 'ahu_sha'))

    rec, _, src_pins, events = audit_thermal41.verify(tmp_path / 'runs', 0, 'R41')
    assert src_pins == {'sub/file.txt': digest(src_file)}
    assert rec['guarded'] == 0
    assert len(events) == 8640
