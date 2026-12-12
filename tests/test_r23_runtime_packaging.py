"""The runtime notebook must execute the same accelerated class as research."""
import json
import numpy as np

from team_tools import build_r04_milestone as builder
from team.research.nmindui_20261209.expected_regret_fast import Team3FastExpectedRegretPolicy
from test_nmindui_pressure_trim import _layout


def test_runtime_notebook_embedded_class_and_sources_match(tmp_path):
    manifest = builder.build(tmp_path/'out', policy='r23fast')
    notebook = json.loads((tmp_path/'out'/manifest['notebook']).read_text(encoding='utf-8'))
    namespace = {}
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code' and cell['id'] not in ('bootstrap', 'official-server'):
            exec(compile(''.join(cell['source']), cell['id'], 'exec'), namespace)
    assert manifest['selected_policy'] == 'Team3FastExpectedRegretPolicy'
    assert manifest['sources'][-1]['path'].endswith('expected_regret_fast.py')
    meta, obs, _ = _layout([[1, 2, 3]])
    local = Team3FastExpectedRegretPolicy(meta)
    embedded = namespace['Team3FastExpectedRegretPolicy'](meta)
    for _ in range(3):
        action = local.get_action(obs); other = embedded.get_action(obs)
        for key in action:
            np.testing.assert_array_equal(action[key], other[key])
    for policy in (local, embedded):
        policy.gain[:] = .002; policy.coupling[:] = 10.
    for tick in range(3):
        plans = []
        for policy in (local, embedded):
            temp = np.array([293., 295., 295.5])
            lo, hi, _, _ = policy._targets(obs, temp, 12.+tick/12., 0)
            plans.append(policy._dispatch(np.arange(3), temp, lo, hi, np.array([-100., 0., 0.]),
                                         temp.copy(), 260., 332., np.full(3, 2.), True))
        for key in plans[0]:
            np.testing.assert_array_equal(plans[0][key], plans[1][key])
    assert local.runtime_fused_rollouts > 0


def test_runtime_research_registers_r04_and_checked_fast():
    from team import evaluate_nmindui_r23_fast as evaluator
    from team_tools import run_nmindui_r23_fast as runner
    assert tuple(evaluator.POLICY_MAP) == runner.POLICIES
    assert runner.BASELINE == 'team3_flow_pressure_r04'


def test_cpu_research_notebook_uses_fast_runner_and_preserves_protocols():
    import ast
    from team_tools.build_kaggle_r23_fast_cpu import make_notebook
    notebook = make_notebook({'source_sha': 'a'*40})
    code = '\n'.join(''.join(cell['source']) for cell in notebook['cells'] if cell['cell_type'] == 'code')
    ast.parse(code)
    assert 'team_tools.run_nmindui_r23_fast' in code
    assert 'team_tools.run_nmindui_pressure' not in code
    assert 'runtime_validation' in code and 'original_strict_comfort_rule_passed' in code
    assert 'r23fast-results.zip' in code and 'r23fast-summary.json' in code
    assert 'r04-summary.json' not in code


def test_checked_evaluator_records_complete_identity_and_reset():
    from team.evaluate_nmindui_r23_fast import CheckedFastPolicy
    meta, obs, _ = _layout([[1, 2, 3]])
    policy = CheckedFastPolicy(meta)
    for _ in range(2):
        policy.get_action(obs)
    counters = policy.experiment_diagnostics()
    assert counters['runtime_action_steps'] == 2
    assert counters['runtime_action_mismatches'] == counters['runtime_rng_mismatches'] == 0
    assert counters['runtime_reference_cpu_s'] >= 0.
    policy.reset()
    assert policy.runtime_action_steps == policy.reference.k == 0
