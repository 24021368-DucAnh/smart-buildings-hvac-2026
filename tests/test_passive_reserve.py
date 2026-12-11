import numpy as np
from test_nmindui_pressure_trim import _layout
from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy
from team.research.nmindui_20261209.passive_reserve import Team3PassiveReservePolicy


def test_restores_only_threatened_side_and_resets():
    meta, obs, _ = _layout([[1, 2, 3]])
    p = Team3PassiveReservePolicy(meta)
    p.seen = p.mass = np.full(3, np.mean(p.comfort))
    p.margin_credit[:] = p.RELAX_MAX
    p.load[:] = [-1e7, 1e7, 0]
    p.mode_step[:] = 0
    if p.now_col is not None:
        obs[p.now_col] = 1
    if p.count_col is not None:
        obs[p.count_col] = 1
    low, high, _, engaged = p._targets(obs, p.seen, p.day_start + 2, 0)
    assert engaged and p.restored_lower == p.restored_upper == 1
    assert low[0] > low[2] == low[1]
    assert high[1] < high[2] == high[0]
    p.reset()
    assert p.restored_lower == p.restored_upper == 0 and not p.margin_credit.any()


def test_off_matches_imported_r20_after_reset():
    meta, obs, _ = _layout([[1, 2, 3]])
    a = Team3PassiveReservePolicy(meta, reserve_enabled=False)
    b = Team3EarnedMarginPolicy(meta)
    for _ in range(2):
        a.reset()
        b.reset()
        for step in range(64):
            x, y = a.get_action(obs), b.get_action(obs)
            for key in x:
                np.testing.assert_array_equal(x[key], y[key])
