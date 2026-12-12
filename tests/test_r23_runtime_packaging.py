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


def test_runtime_research_registers_r04_and_checked_fast():
    from team import evaluate_nmindui_r23_fast as evaluator
    from team_tools import run_nmindui_r23_fast as runner
    assert tuple(evaluator.POLICY_MAP) == runner.POLICIES
    assert runner.BASELINE == 'team3_flow_pressure_r04'
