"""A large zone population must contribute more than a small one to forecast errors."""
import math
import pytest
from team_tools.audit_thermal41 import pool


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
