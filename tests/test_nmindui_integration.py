"""Portable behavioral tests for inherited/adapted nmindui research policies."""
import hashlib
import json
from pathlib import Path
import numpy as np
from team.research.nmindui_20261209 import nmindui_original as ORIGINAL, policy as policy_module, policy_next
LEAF = Path(__file__).resolve().parents[1]/"team/research/nmindui_20261209"

def fixture(nz=3):
    names = [f'VAV_{i}_zone_air_temperature_sensor' for i in range(1, nz + 1)]
    names += ['ahs_ahu_1_outside_air_temperature_sensor', 'hws_supply_water_temperature_sensor',
              'comfort_mode_now', 'num_occupants']
    meta = {
        'n_continuous_action': 5 + 2*nz, 'n_discrete_action': 2,
        'observation_field_names': names,
        'zone_action_indices': {f'VAV_{i}': {'supply_air_damper_percentage_command': 5+2*(i-1),
                                           'reheat_valve_percentage_command': 6+2*(i-1)} for i in range(1, nz+1)},
        'ahu_zone_assignments': {'ahu_1': [f'room_{i}' for i in range(1, nz+1)]},
        'temp_indices': [0], 'pressure_indices': [1, 4], 'recirculation_indices': [2], 'water_indices': [3],
        'comfort_temp_window': [293.15, 297.15],
        'morning_start_hour': 6, 'evening_start_hour': 19,
    }
    obs = np.array([291.0]*nz + [260.0, 332.0, 1.0, float(nz)], dtype=np.float32)
    return meta, obs

def assert_action(action, meta):
    assert set(action) == {'continuous_action', 'discrete_action'}
    c, d = action['continuous_action'], action['discrete_action']
    assert c.shape == (meta['n_continuous_action'],) and c.dtype == np.float32
    assert d.shape == (meta['n_discrete_action'],) and d.dtype == np.int32
    assert np.isfinite(c).all() and (np.abs(c) <= 1).all()
    assert np.isin(d, [0, 1]).all()

def test_reset_clears_action_from_previous_episode():
    # Removing the reset fix makes this fail: a bad first obs reuses the old action.
    module = policy_module
    meta, obs = fixture()
    policy = module.Team3HeatBalancePolicy(meta)
    previous = policy.get_action(obs)
    policy.reset()
    after_reset = policy.get_action(np.array([], dtype=np.float32))
    fresh = module.Team3HeatBalancePolicy(meta).get_action(np.array([], dtype=np.float32))
    assert after_reset is not previous
    for key in fresh:
        np.testing.assert_array_equal(after_reset[key], fresh[key])

def test_r01_preserves_original_actions_and_observations():
    module = policy_module
    for nz in (1, 3, 12):
        meta, obs = fixture(nz)
        original, candidate = ORIGINAL.HeatBalanceDispatchPolicy(meta), module.Team3HeatBalancePolicy(meta)
        for k in range(20):
            current = obs.copy()
            current[:nz] += np.float32(0.02*k)
            before = current.tobytes()
            expected, actual = original.get_action(current), candidate.get_action(current)
            assert current.tobytes() == before
            assert_action(actual, meta)
            for key in actual:
                np.testing.assert_array_equal(actual[key], expected[key])
        assert candidate.stats.get('guarded_steps', 0) == 0

def test_reset_fresh_replay_is_exact():
    module = policy_module
    meta, obs = fixture()
    policy = module.Team3HeatBalancePolicy(meta)
    expected = [policy.get_action(obs.copy()) for _ in range(10)]
    policy.reset()
    fresh = module.Team3HeatBalancePolicy(meta)
    for action in expected:
        for instance in (policy, fresh):
            actual = instance.get_action(obs.copy())
            for key in action:
                np.testing.assert_array_equal(action[key], actual[key])

def test_r02_trim_only_persistent_cold_shortfall():
    module = policy_module
    meta, obs = fixture()
    policy = module.Team3HeatBalanceTrimPolicy(meta)
    policy.get_action(obs)
    assert np.all(policy.trim > 0)
    assert policy.trim_steps == 1
    assert np.all(policy.trim <= 1.2)
    # Outside air warms up: the existing correction decays, without applying it.
    obs[3] = 300.0
    previous = policy.trim.copy()
    policy.get_action(obs)
    np.testing.assert_allclose(policy.trim, 0.94*previous)
    assert policy.trim_steps == 1
    policy.reset()
    np.testing.assert_array_equal(policy.trim, np.zeros(3))
    assert policy.trim_steps == 0

def test_r02_flag_off_preserves_r01_actions():
    module = policy_module
    meta, obs = fixture()
    expected, candidate = module.Team3HeatBalancePolicy(meta), module.Team3HeatBalanceTrimPolicy(meta, trim_enabled=False)
    for _ in range(15):
        actual, reference = candidate.get_action(obs.copy()), expected.get_action(obs.copy())
        for key in reference:
            np.testing.assert_array_equal(actual[key], reference[key])
    assert candidate.trim_steps == 0

def test_r02_does_not_trim_released_or_unoccupied_zones():
    module = policy_module
    meta, obs = fixture()
    policy = module.Team3HeatBalanceTrimPolicy(meta)
    policy.seen = obs[:3].copy()
    policy.mass = policy.seen.copy()
    policy.leaving = True
    policy.released[1] = True
    low, _, _, _ = policy._targets(obs, policy.seen.copy(), 10.0, 1)
    assert low[1] == meta['comfort_temp_window'][0] - policy.OCC_RELEASE_COLD
    assert policy.trim[1] == 0
    obs[-2] = 0
    previous = policy.trim.copy()
    policy._targets(obs, policy.seen.copy(), 21.0, 1)
    np.testing.assert_allclose(policy.trim, 0.94*previous)

def test_candidate_return_is_weighted_by_its_own_flow():
    module = policy_next
    meta, _ = fixture(2)
    policy = module.Team3ReturnMixPolicy(meta)
    policy.grid_p = np.array([2000.])
    policy.grid_s = np.array([285.])
    policy.grid_r = np.array([0.7])
    group, temp = np.array([0, 1]), np.array([290., 294.])
    g = np.array([[1., 3.]])*policy.AIR_WK
    actual = policy._score(group, temp, g, np.array([289., 289.]), np.array([297., 297.]),
                           np.zeros(2), temp.copy(), 280., 332.)
    np.testing.assert_allclose(actual['return'], [293.])
    np.testing.assert_allclose(actual['mixed'], [289.1])
    np.testing.assert_allclose(actual['supply'], [[285.]])
    np.testing.assert_allclose(actual['chiller'], [4*policy.AIR_WK*4.1/policy.COOLING_COP])
    assert np.isfinite(actual['cost']).all()

def test_equal_zone_temperatures_give_equal_return_for_any_candidate():
    module = policy_next
    meta, _ = fixture(2)
    policy = module.Team3ReturnMixPolicy(meta)
    policy.grid_p = np.array([200., 2000.])
    policy.grid_s = np.array([285., 285.])
    policy.grid_r = np.array([0.7, 0.7])
    actual = policy._score(np.array([0, 1]), np.array([295., 295.]), np.array([[1., 3.], [8., 2.]]),
                           np.array([293., 293.]), np.array([297., 297.]), np.zeros(2), np.array([295., 295.]), 280., 332.)
    np.testing.assert_allclose(actual['return'], [295., 295.])

def test_next_flag_off_matches_r01_and_never_guards():
    module = policy_next
    baseline = policy_module
    meta, obs = fixture()
    original = baseline.Team3HeatBalancePolicy(meta)
    disabled = module.Team3ReturnMixPolicy(meta, consistent_return=False)
    enabled = module.Team3ReturnMixPolicy(meta)
    for _ in range(20):
        expected, actual = original.get_action(obs.copy()), disabled.get_action(obs.copy())
        enabled.get_action(obs.copy())
        for key in expected:
            np.testing.assert_array_equal(expected[key], actual[key])
    assert enabled.stats.get('guarded_steps', 0) == 0
    assert enabled.rescore_calls > 0

def test_selected_plan_matches_current_candidate_mix_and_coil_caps():
    module = policy_next
    meta, _ = fixture()
    policy = module.Team3ReturnMixPolicy(meta)
    group, temp = np.array([0, 1, 2]), np.array([290., 294., 299.])
    plan = policy._dispatch(group, temp, np.full(3, 293.3), np.full(3, 297.), np.zeros(3),
                            temp.copy(), 305., 332., np.full(3, 2.), True)
    assert plan['run'] == 1
    back = np.dot(plan['conductance'], temp)/plan['conductance'].sum()
    mixed = plan['recirc']*back+(1-plan['recirc'])*305.
    np.testing.assert_allclose(plan['supply'], min(plan['setpoint'], mixed))
    assert np.all(plan['coil'] <= plan['conductance']*np.maximum(policy.DISCHARGE_LIMIT-plan['supply'], 0)+1e-8)

def test_rescored_coil_can_cross_old_mask_and_is_pump_realisable():
    module = policy_next
    meta, _ = fixture(2)
    policy = module.Team3ReturnMixPolicy(meta)
    policy.grid_p, policy.grid_s, policy.grid_r = np.array([2000.]), np.array([305.]), np.array([0.7])
    temp, low, high = np.array([290., 300.]), np.array([293., 293.]), np.array([297., 297.])
    g = np.array([[10000., 100.]])
    actual = policy._score(np.array([0, 1]), temp, g, low, high, np.zeros(2), temp.copy(), 290., 300.)
    assert actual['coil'][0, 0] > 0
    supply = actual['supply'][0, 0]
    water_cap = policy.COIL_WK*np.sqrt(20.)*(300.-supply)
    assert np.all(actual['coil'] <= water_cap+1e-8)
    want = actual['coil'][0]/(policy.COIL_WK*(300.-supply))
    pressure = min(20., float(want.max()**2*1.03))
    valve = np.minimum(want/np.sqrt(pressure), 1.)
    delivered = np.minimum(policy.COIL_WK*np.sqrt(pressure)*valve*(300.-supply),
                            g[0]*max(policy.DISCHARGE_LIMIT-supply, 0))
    np.testing.assert_allclose(delivered, actual['coil'][0], rtol=1e-12)

def test_exact_submission_and_embedded_policy_parity():
    provenance = json.loads((LEAF/'PROVENANCE.json').read_text(encoding='utf-8'))
    assert hashlib.sha256((LEAF/'nmindui_original.py').read_bytes()).hexdigest() == provenance['upstream_source_sha256']
    manifest = json.loads((LEAF/'R01_MANIFEST.json').read_text(encoding='utf-8'))
    notebook = (LEAF/manifest['notebook']).resolve()
    assert hashlib.sha256(notebook.read_bytes()).hexdigest() == manifest['notebook_sha256']
    nb = json.loads(notebook.read_text(encoding='utf-8'))
    namespace = {}
    for cell in nb['cells']:
        if cell['cell_type'] == 'code':
            source = ''.join(cell['source'])
            compile(source, '<notebook-cell>', 'exec')
            assert cell['execution_count'] is None and not cell['outputs']
            if cell['metadata'].get('role') == 'policy':
                exec(compile(source, '<embedded-policy>', 'exec'), namespace)
    meta, obs = fixture()
    a, b = policy_module.Team3HeatBalancePolicy(meta), namespace['Team3HeatBalancePolicy'](meta)
    for _ in range(20):
        actual, expected = a.get_action(obs.copy()), b.get_action(obs.copy())
        for key in actual:
            np.testing.assert_array_equal(actual[key], expected[key])


def test_public_evidence_does_not_promote_incomplete_r03():
    evidence = LEAF/'evidence'
    r01 = json.loads((evidence/'R01_FULL_RESULTS.json').read_text(encoding='utf-8'))
    assert len(r01['cases']) == 5 and all(row['steps'] == 8640 for row in r01['cases'])
    assert abs(sum(row['loss'] for row in r01['cases'])/5-r01['mean_loss']) < 1e-12
    r03 = json.loads((evidence/'R03_PARTIAL_RESULTS.json').read_text(encoding='utf-8'))
    assert r03['completed_cases'] == 3 and r03['full_suite_mean'] is None
    assert r03['release_allowed'] is False
