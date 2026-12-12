import json
import numpy as np
import pytest

from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy as R20
from team.research.nmindui_20261209.storage_reachability import Team3StoragePolicy as R27, latest_ramp
from team_tools import build_r04_milestone, run_nmindui_r20
from test_nmindui_pressure_trim import _layout


def layout():
    m, obs, _ = _layout([[1, 2, 3]])
    m['observation_field_names'] += ['hod_sin_000', 'hod_cos_000', 'dow_sin_000', 'dow_cos_000']
    obs[:3] = [272., 273., 275.]
    obs[5:7] = 0.
    return m, np.r_[obs, np.sin(np.pi/3), np.cos(np.pi/3), 0., 1.]


def test_inverse_matches_direct_simulation():
    rng = np.random.default_rng(27)
    for steps in (5, 16, 36):
        air, mass = rng.uniform(265, 293, (2, 40))
        target = np.full(40, 294.)
        required = rng.uniform(270, 295, 40)
        expected = np.zeros(40, int)
        for duration in range(1, steps-2):
            simulated = mass.copy()
            for tick in range(1, steps+1):
                t = air + (target-air)*min(1., tick/duration)
                simulated += .022*(t-simulated)
            expected[simulated >= required] = duration
        np.testing.assert_array_equal(latest_ramp(air, mass, target, required, steps, .022), expected)


@pytest.mark.parametrize('skip,arrived', [(False, False), (True, True), (False, True)])
def test_history_only_complete_mornings_with_observed_arrivals(skip, arrived):
    m, obs = layout()
    p = R27(m)
    p.seen = np.array([292., 295., 297.])
    for tick in range(36):
        if skip and tick == 3:
            continue
        assert not p.history_days
        p._observe_morning(p.day_start+tick/12., True, int(arrived), True)
    assert p.history_days == int(arrived and not skip)
    np.testing.assert_allclose(p.history_gap, [36*1.15*p.history_days, 0., 0.])
    p.reset()
    assert p.history_days == 0 and not p.history_gap.any()


def prepare(policy):
    if hasattr(policy, "history_gap"):
        policy.history_days = 3
        policy.history_gap[1] = 8.
    policy.mass = np.full(3, 266.)
    policy.coupling[:] = 2400.
    policy.lead_scale = 4.


@pytest.mark.parametrize('case', ['disabled', 'early', 'arrival', 'clock', 'invalid', 'warm', 'bad_flow'])
def test_identity_when_no_reliable_capacity_or_no_need(case):
    m, obs = layout()
    if case == 'clock':
        m['observation_field_names'] = m['observation_field_names'][:-4]
        obs = obs[:-4]
    p, b = R27(m, storage_enabled=case != 'disabled'), R20(m)
    for a in p, b:
        prepare(a)
        if case == 'warm':
            a.mass[:] = 294.
    if case == 'early':
        p.history_days = 2
    if case == 'arrival':
        obs[p.count_col] = 1.
    if case == 'invalid':
        obs[p.temp_col[0]] = np.nan
    if case == 'bad_flow':
        obs[p.flow_col[1]] = np.nan
    x, y = p.get_action(obs), b.get_action(obs)
    for k in x:
        np.testing.assert_array_equal(x[k], y[k])
    assert not p.storage_steps and not p.stats.get('guarded_steps')


def test_only_cold_history_room_advanced_and_packaged(tmp_path):
    m, obs = layout()
    with run_nmindui_r20.configured_core(storage=True):
        assert run_nmindui_r20.core.POLICIES == (R20.name, R27.name)
    dest = tmp_path/'m47'
    manifest = build_r04_milestone.build(dest, policy='r27')
    scope = {}
    for cell in json.loads((dest/manifest['notebook']).read_bytes())['cells']:
        if cell['cell_type'] == 'code' and cell['id'] not in ('bootstrap','official-server'):
            exec(''.join(cell['source']), scope)
    p, embedded, reference = R27(m), scope[manifest['selected_policy']](m), R20(m)
    for a in p, embedded, reference:
        prepare(a)
    x, y, base = [a.get_action(obs) for a in (p, embedded, reference)]
    assert p.advanced_zones == embedded.advanced_zones == 1
    assert p.urgent_zones == embedded.urgent_zones == 1
    assert np.flatnonzero(p.debug[1] > reference.debug[1]).tolist() == [1]
    for k in x:
        np.testing.assert_array_equal(x[k], y[k])
    assert any(np.any(x[k] != base[k]) for k in x)
    assert not p.stats.get('guarded_steps')


def test_unreachable_is_distinct_from_an_exact_one_tick_solution():
    air = mass = np.full(2, 290.)
    target = np.full(2, 294.)
    maximum_mass = 294.-4.*.978**12
    required = np.array([295., maximum_mass-.001])
    np.testing.assert_array_equal(latest_ramp(air, mass, target, required, 12, .022), [0, 1])
