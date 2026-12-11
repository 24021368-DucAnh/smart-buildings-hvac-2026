"""User-run contracts for observation-only R06 diagnostics."""
from unittest.mock import patch
import numpy as np
import pytest

from team_tools.r06_shadow import (
    R04ShadowPolicy, ShadowCollector, analyse_grid, pump_command,
)
from team.research.nmindui_20261209.guarded_rank import Team3ComponentGuardPolicy
from test_nmindui_pressure_trim import _layout, _assert_same_action
from test_r06_component_guard import fixture


def test_rejection_overlap_and_frozen_selector_agree_without_input_mutation():
    policy, args = fixture(coil=[[10., 0.], [0., 1.]],
                           miss=[[.001, 0.], [0., .0005]], chiller=[20., 21.])
    before = [a.copy() for a in args[:-1]]
    report = analyse_grid(policy, *args)
    assert report['selected'] == policy._rank_candidates(*args) == 0
    assert report['unrestricted'] == 1
    assert set(report['reasons'][1]) == {'chiller', 'zone_coil', 'zone_miss'}
    assert report['positive_zones']['coil'][1] == [1]
    for old, current in zip(before, args[:-1]):
        np.testing.assert_array_equal(old, current)


def test_strict_dominance_and_tie_floor_are_reported_separately():
    policy, args = fixture()
    report = analyse_grid(policy, *args)
    assert report['selected'] == 1
    assert report['eligible'][1] and report['strict'][1]
    args[0][:] = 400.
    args[2][:] = 1.
    args[5][:] = [10., 0.]
    report = analyse_grid(policy, *args)
    assert report['selected'] == report['baseline'] == 0
    assert report['eligible'].all() and not report['strict'].any()
    assert report['reasons'][1] == ['not_strict_proxy_improvement']


def test_off_reference_blocks_even_if_unrestricted_wants_on():
    policy, args = fixture(off=400.)
    report = analyse_grid(policy, *args)
    assert report['baseline'] is None and report['selected'] is None
    assert report['unrestricted'] == 1
    assert report['reasons'][1] == ['reference_off']


def test_nonfinite_grid_is_not_silently_counted():
    policy, args = fixture()
    args[5][1, 0] = np.nan
    with pytest.raises(ValueError, match='finite'):
        analyse_grid(policy, *args)


def test_global_pump_can_mask_an_increase_at_one_ahu():
    # COIL_WK is factored out to make wants 2 -> 3 at AHU0, AHU1 remains 4.
    k = Team3ComponentGuardPolicy.COIL_WK
    supply = np.array([285., 285.])
    base = np.array([2.*k*45., 4.*k*45.])
    alternative = np.array([3.*k*45., 4.*k*45.])
    assert pump_command(base, supply, 330.)['pressure'] == pytest.approx(16.48)
    assert pump_command(alternative, supply, 330.)['pressure'] == pytest.approx(16.48)
    assert pump_command(alternative[:1], supply[:1], 330.)['pressure'] > 9.


def test_witness_pump_formula_and_no_physical_boost_claim():
    before = pump_command([16650.], [285.], 330.)
    after = pump_command([16159.774269067711], [286.5], 330.)
    assert before['pressure'] == pytest.approx(8.96696758570342)
    assert after['pressure'] == pytest.approx(9.039287876819683)
    assert not before['threshold_over_9'] and after['threshold_over_9']
    assert 'actual_boost_executed' not in after


def test_whole_action_matches_r04_over_observations_and_reset(tmp_path):
    meta, obs, _ = _layout([[1, 3, 4], [2, 5]], different_normalizers=True)
    from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
    base = Team3FlowPreservingPressurePolicy(meta)
    shadow = R04ShadowPolicy(meta, max_samples=2, top_k=2)
    for step in range(5):
        reading = obs.copy()
        reading[0] += np.float32(step * .03)
        before = reading.copy()
        _assert_same_action(shadow.get_action(reading), base.get_action(reading))
        np.testing.assert_array_equal(reading, before)
    assert shadow.collector.action_checks == 5
    assert not shadow.collector.errors
    shadow.reset()
    base.reset()
    _assert_same_action(shadow.get_action(obs), base.get_action(obs))
    assert shadow.collector.action_checks == 1


def test_probe_failure_preserves_r04_action_but_marks_diagnostics_invalid():
    meta, obs, _ = _layout([[1, 2]])
    shadow = R04ShadowPolicy(meta)
    with patch('team_tools.r06_shadow.probe_dispatch', side_effect=RuntimeError('injected')):
        shadow.get_action(obs)
    assert shadow.collector.action_checks == 1
    assert shadow.collector.errors
    assert shadow.collector.receipt(1)['status'] == 'FAILED_DIAGNOSTICS'


def test_identity_mismatch_raises_outside_native_fallback():
    meta, obs, _ = _layout([[1, 2]])
    shadow = R04ShadowPolicy(meta)
    wrong = {'continuous_action': np.zeros(1), 'discrete_action': np.zeros(1)}
    with patch.object(shadow.reference, 'get_action', return_value=wrong):
        with pytest.raises(RuntimeError, match='R04 action identity'):
            shadow.get_action(obs)
    assert shadow.collector.identity_mismatches == 1


def test_sample_cap_does_not_stop_aggregate_counts():
    collector = ShadowCollector(max_samples=1, top_k=2)
    policy, args = fixture()
    report = analyse_grid(policy, *args)
    # Feed the exact production aggregation path repeatedly; sample size is independent.
    for _ in range(3):
        collector.record_grid(report)
        collector.save_example({'example': True})
    assert collector.counts['rank_evaluations'] == 3
    assert collector.counts['r06_changes'] == 3
    assert len(collector.examples) == 1
    assert collector.samples_dropped == 2


def test_incomplete_action_count_is_never_success():
    assert ShadowCollector().receipt(288)['status'] == 'INCOMPLETE'


def test_partial_dispatch_cannot_masquerade_as_complete_step():
    meta, obs, _ = _layout([[1, 2], [3, 4]])
    shadow = R04ShadowPolicy(meta)
    with patch.object(shadow.policy, '_dispatch', side_effect=RuntimeError('native failure')):
        # Depending on the observation, fallback may or may not equal the reference.
        try:
            shadow.get_action(obs)
        except RuntimeError as exc:
            assert 'R04 action identity' in str(exc)
    assert shadow.collector.receipt(1)['status'] != 'DIAGNOSTIC_COMPLETE'


def test_copied_probe_matches_known_witness_without_writing_owner_or_inputs():
    import json
    from pathlib import Path
    from team_tools.verify_r06_plant_witness import make_dispatch_state
    from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
    from team_tools.r06_shadow import probe_dispatch
    root = Path(__file__).resolve().parents[1]
    record = json.loads((root/'team/research/nmindui_20261209/R06_WITNESS_VERIFIED_20261211.json').read_text())
    # Synthetic inputs pinned by the existing source fixture; no episode reachability claim.
    owner = make_dispatch_state(Team3FlowPreservingPressurePolicy, 832.5)
    temp = np.array([285.]+[306.]*10)
    low, high = np.full(11, 293.), np.full(11, 305.25)
    load = np.array([119546.]+[156437.25]*10)
    rated = 832.5/(owner.AIR_WK*owner.DAMPER_FLOOR*np.sqrt(.1))
    args = (np.arange(11), temp, low, high, load, temp.copy(), 1705./6., 330., np.full(11, rated), True)
    baseline = owner._dispatch(*args)
    arrays = {k: v.copy() for k, v in vars(owner).items() if isinstance(v, np.ndarray)}
    counters = {k: v for k, v in vars(owner).items() if type(v) in (int, float)}
    before = [v.copy() if isinstance(v, np.ndarray) else v for v in args]
    report, rows = probe_dispatch(owner, args, baseline, 3)
    assert report['selected'] == record['selected_row']['index'] == 44
    assert report['baseline'] == record['reference_row']['index'] == 2
    for key, value in arrays.items():
        np.testing.assert_array_equal(getattr(owner, key), value)
    assert all(getattr(owner, k) == v for k, v in counters.items())
    for old, current in zip(before, args):
        np.testing.assert_array_equal(old, current)
    assert any(row['index'] == 44 and row['eligible'] for row in rows)
    assert all('native_cost_proxy' in row and 'stable_post_cost_rank_zero_based' in row for row in rows)


def test_lost_grid_capture_on_ranked_off_is_an_error_not_a_valid_early_off():
    from team_tools.verify_r06_plant_witness import make_dispatch_state
    from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
    from team_tools.r06_shadow import probe_dispatch, _Probe
    owner = make_dispatch_state(Team3FlowPreservingPressurePolicy, 832.5)
    temp = np.full(11, 293.-1e-8)
    args = (np.arange(11), temp, np.full(11, 293.), np.full(11, 300.), np.zeros(11),
            temp.copy(), 290., 330., np.full(11, 21.), True)
    baseline = owner._dispatch(*args)
    assert baseline['run'] == 0
    with patch.object(_Probe, '_rank_candidates', return_value=None):
        with pytest.raises(ValueError, match='missing shadow grid report on ranked dispatch'):
            probe_dispatch(owner, args, baseline, 3)


def test_finish_step_masks_other_ahu_and_keeps_counting_after_sample_cap():
    import copy
    from types import SimpleNamespace
    collector = ShadowCollector(max_samples=1)
    # This ON-branch composition test uses much larger coil proxies than the
    # helper's default ~10. Its default OFF cost 1500 would correctly beat both
    # ON rows (~17267 and ~17326), preventing the pump/cap assertions being reached.
    policy, args = fixture(coil=[[16650., 0.], [16159.774269067711, 0.]], off=20000.)
    report = analyse_grid(policy, *args)
    assert report['cost_off'] > max(report['native_cost'])
    assert report['baseline'] == 0 and report['selected'] == report['unrestricted'] == 1
    rows = [dict(index=0, coil_proxy_by_zone=[16650., 0.], supply_kelvin=285.),
            dict(index=1, coil_proxy_by_zone=[16159.774269067711, 0.], supply_kelvin=286.5)]
    owner = SimpleNamespace(nz=3, members=[np.array([0, 1]), np.array([2])],
                            water_slot=[0], COMFORT_W_PER_K=policy.COMFORT_W_PER_K, k=0)
    for step in range(3):
        owner.k = step+1
        collector.record_grid(report)
        collector.pending = [
            {'group': np.array([0, 1]), 'water': 330., 'report': report, 'rows': copy.deepcopy(rows),
             'plan': {'coil': np.array([16650., 0.]), 'supply': np.full(2, 285.), 'run': 1, 'miss': .001}},
            {'group': np.array([2]), 'water': 330., 'report': None, 'rows': [],
             'plan': {'coil': np.array([4.*policy.COIL_WK*45. if step<2 else 0.]),
                      'supply': np.array([285.]), 'run': int(step<2), 'miss': 0.}}]
        collector.finish_step(owner)
    saved = collector.examples[0]
    alternative = next(row for row in saved['rows'] if row['index']==1)
    assert alternative['global_pump_formula']['pressure'] == pytest.approx(16.48)
    assert alternative['delta_global_pump_pressure'] == pytest.approx(0.)
    assert not alternative['new_threshold_over_9']
    assert collector.counts['complete_steps'] == collector.counts['rank_evaluations'] == 3
    assert collector.counts['r06_selected_global_pump_increase'] == 1
    assert collector.counts['r06_selected_new_threshold_over_9'] == 1
    assert collector.counts['unrestricted_global_pump_increase'] == 1
    assert len(collector.examples) == 1 and collector.samples_dropped == 2


def test_ranked_off_example_preserves_off_reference_cost():
    from types import SimpleNamespace
    collector = ShadowCollector()
    policy, args = fixture(off=400.)
    report = analyse_grid(policy, *args)
    owner = SimpleNamespace(nz=2, members=[np.array([0, 1])], water_slot=[],
                            COMFORT_W_PER_K=policy.COMFORT_W_PER_K, k=1)
    collector.pending = [{'group': np.array([0, 1]), 'water': 330., 'report': report,
        'plan': {'coil': np.zeros(2), 'supply': np.full(2, 290.), 'run': 0,
                 'miss': 400./policy.COMFORT_W_PER_K},
        'rows': [dict(index=1, coil_proxy_by_zone=[9., 0.], supply_kelvin=285.)]}]
    collector.finish_step(owner)
    example = collector.examples[0]
    assert example['baseline_index'] is None
    assert example['off_option']['cost_proxy'] == example['reference']['native_cost_proxy'] == 400.
    assert example['reference']['run'] == 0
