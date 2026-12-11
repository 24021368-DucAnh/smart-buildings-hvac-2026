"""R18 notebook replay and CPU export contracts; no simulator execution."""
import ast
from copy import deepcopy
import hashlib
import json

import numpy as np
import pytest

from team_tools import build_r18_milestone as builder
from team_tools import build_kaggle_r18_cpu as cpu
from team_tools import audit_r18_results as audit
from team_tools import run_nmindui_r18 as runner
from team.research.nmindui_20261209.occupancy_rearm import Team3OccupancyRearmPolicy
from test_nmindui_pressure_trim import _layout, _assert_same_action


def test_embedded_policy_replays_rearm_and_normal_actions(tmp_path, monkeypatch):
    monkeypatch.setattr(builder.base, "_source_revision", lambda unused: ("a" * 40, False))
    manifest = builder.build(tmp_path / 'milestone')
    assert manifest['status'] == 'PREPARED_NOT_KAGGLE_VERIFIED'
    assert manifest['milestone'] == 'R18_M34_20261211'
    assert manifest['selected_policy'] == 'Team3OccupancyRearmPolicy'
    assert manifest['dev_small_reference']['status'] == 'NOT_RUN'
    assert manifest['kaggle_score'] is None
    notebook = json.loads((tmp_path / 'milestone' / manifest['notebook']).read_bytes())
    namespace = {}
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            code = ''.join(cell['source'])
            tree = ast.parse(code)
            assert not any(isinstance(n, ast.ImportFrom) and n.level for n in ast.walk(tree))
            if cell['id'] not in ('bootstrap', 'official-server'):
                exec(code, namespace)
    embedded = namespace['Team3OccupancyRearmPolicy']
    meta, obs, _ = _layout([[1, 2, 3]])
    a, b = Team3OccupancyRearmPolicy(meta), embedded(meta)
    for policy in (a, b):
        policy.count_1, policy.count_2 = 3., 2.
        policy.leaving = True
        policy.departures[:] = 1
        policy.released[:] = True
    obs[a.count_col] = 3.
    _assert_same_action(a.get_action(obs), b.get_action(obs))
    assert a.r18_rearm_events == b.r18_rearm_events == 1
    np.testing.assert_array_equal(a.departures, [0, 0, 0])
    np.testing.assert_array_equal(b.departures, [0, 0, 0])
    assert not a.day_off and not b.day_off
    assert not a.released.any() and not b.released.any()
    for layout in ([[1, 2], [3]], [list(range(1, 40))]):
        meta, obs, _ = _layout(layout, different_normalizers=True)
        a, b = Team3OccupancyRearmPolicy(meta), embedded(meta)
        for now in (0., 3600., 28800., 43200., 72000.):
            obs[a.now_col] = now
            _assert_same_action(a.get_action(obs), b.get_action(obs))
        a.reset(); b.reset()
        _assert_same_action(a.get_action(obs), b.get_action(obs))
    executable = [''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code']
    assert hashlib.sha256(builder.base._json_bytes(executable)).hexdigest() == manifest['control_sha256']
    assert hashlib.sha256((tmp_path / 'milestone' / manifest['notebook']).read_bytes()).hexdigest() == manifest['notebook_sha256']


def test_milestone_refuses_uncommitted_policy_source(tmp_path, monkeypatch):
    monkeypatch.setattr(builder.base, '_source_revision', lambda unused: ('a' * 40, True))
    with pytest.raises(ValueError, match='commit numerical sources'):
        builder.build(tmp_path / 'dirty')
    assert not (tmp_path / 'dirty').exists()


def test_milestone_pilot_metadata_is_optional_and_has_no_fixed_gain(tmp_path, monkeypatch):
    monkeypatch.setattr(builder.base, "_source_revision", lambda unused: ("a" * 40, False))
    default = builder.build(tmp_path / 'default')
    assert 'pilot_reference' not in default
    reference = {'decision': 'ACTUAL_FIXTURE_RESULT', 'relative_loss_reduction_percent': -2.}
    manifest = builder.build(tmp_path / 'with-reference', pilot_reference=reference)
    assert manifest['pilot_reference'] == reference
    notebook = json.loads((tmp_path / 'with-reference' / manifest['notebook']).read_bytes())
    prose = ''.join(''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'markdown')
    assert '0.05181660' not in prose


def test_embedding_rejects_changed_relative_import_before_output(tmp_path, monkeypatch):
    monkeypatch.setattr(builder.base, "_source_revision", lambda unused: ("a" * 40, False))
    source = tmp_path / 'sources'
    source.mkdir()
    for _, name, _ in builder.POLICY_SOURCES:
        (source / name).write_bytes((builder.ROOT / builder.base.SOURCE / name).read_bytes())
    (source / 'PROVENANCE.json').write_bytes((builder.ROOT / builder.base.SOURCE / 'PROVENANCE.json').read_bytes())
    path = source / 'occupancy_rearm.py'
    path.write_text(path.read_text().replace('from .pressure_trim import Team3FlowPreservingPressurePolicy',
                                           'from .pressure_trim import Team3FlowPreservingPressurePolicy as Parent'))
    monkeypatch.setattr(builder.base, 'SOURCE', source)
    with pytest.raises(ValueError, match='exactly one import'):
        builder.build(tmp_path / 'bad')
    assert not (tmp_path / 'bad').exists()


def cpu_scope(manifest):
    notebook = cpu.make_notebook(manifest)
    scope = {}
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            ast.parse(''.join(cell['source']))
        if cell['id'] in ('settings', 'helpers'):
            exec(''.join(cell['source']), scope)
    return notebook, scope


def test_cpu_notebook_roundtrip_binds_source_and_rejects_literal_tampering(tmp_path):
    manifest = dict(source_sha='a' * 40, source_zip_sha256='b' * 64,
                    source_zip='r18-source.zip.bin', notebook='kaggle-r18-cpu.ipynb',
                    runner_module='team_tools.run_nmindui_r18',
                    protocol={'policies': list(runner.POLICIES), 'max_wall_seconds': 14400})
    notebook, scope = cpu_scope(manifest)
    assert scope['MODE'] == 'full'
    assert scope['POLICIES'] == ('team3_flow_pressure_r04', 'team3_occupancy_rearm_r18')
    assert scope['SOURCE_MANIFEST'] == manifest
    raw = cpu.base.write_json
    (tmp_path / cpu.NOTEBOOK_NAME).write_bytes(builder.base._json_bytes(notebook))
    manifest['notebook_sha256'] = cpu.base.sha256(tmp_path / cpu.NOTEBOOK_NAME)
    (tmp_path / 'manifest.json').write_bytes(builder.base._json_bytes(manifest))
    with audit.profile():
        assert audit.inherited.package_pins(tmp_path / 'manifest.json')['source_sha'] == 'a' * 40
    helpers = next(c for c in notebook['cells'] if c['id'] == 'helpers')
    helpers['source'][0] = helpers['source'][0].replace('a' * 40, 'c' * 40)
    (tmp_path / cpu.NOTEBOOK_NAME).write_bytes(builder.base._json_bytes(notebook))
    manifest['notebook_sha256'] = cpu.base.sha256(tmp_path / cpu.NOTEBOOK_NAME)
    (tmp_path / 'manifest.json').write_bytes(builder.base._json_bytes(manifest))
    with audit.profile(), pytest.raises(ValueError, match='manifest literal'):
        audit.inherited.package_pins(tmp_path / 'manifest.json')


def test_cpu_summary_requires_exact_boolean_gates_and_preserves_review(tmp_path):
    _, scope = cpu_scope({'status': 'NOT_RUN_ON_KAGGLE'})
    prefix = 'fixture'
    jobs = [dict(id=f'{prefix}-{i:03}', scenario=scenario, policy=policy)
            for i, (scenario, policy) in enumerate(
                ((s, p) for s in scope['ROSTER'] for p in scope['POLICIES']), 1)]
    driver = dict(status='SUCCEEDED_FULL', steps=8640, source_sha='b' * 40,
                  workers=1, retries=0, jobs_expected=jobs)
    report = dict(driver_status='SUCCEEDED_FULL', steps=8640, source_sha='b' * 40,
                  rows=[dict(scenario=s, baseline={'loss': .1}, candidate={'loss': .099}, delta_loss=-.001)
                        for s in scope['ROSTER']], mean_loss=dict(zip(scope['POLICIES'], [.1, .099])),
                  gates=dict.fromkeys(runner.GATE_KEYS, True), status='ELIGIBLE_FOR_REVIEW',
                  r18_contract_review_precondition={'source_sha': 'b' * 40})
    index = {'attempts': [{**job, 'status': 'VERIFIED'} for job in jobs]}
    for name, value in (('driver.json', driver), ('report.json', report), ('index.json', index)):
        cpu.base.write_json(tmp_path / name, value)
    def summarize():
        return scope['summarize'](tmp_path, {}, 'b' * 40, {}, 'full', 8640, prefix, 1., 'driver', None)
    result = summarize()
    assert result['status'] == 'VERIFIED_FULL'
    assert result['r18_contract_review_precondition'] == report['r18_contract_review_precondition']
    mutations = [lambda g: g.pop('occupancy_rearm_contract'),
                 lambda g: g.update(occupancy_rearm_contract=1), lambda g: g.update(extra=True)]
    for mutate in mutations:
        bad = deepcopy(report); mutate(bad['gates'])
        (tmp_path / 'report.json').write_bytes(builder.base._json_bytes(bad))
        result = summarize()
        assert result['status'] == 'FAILED_VALIDATION'
        assert result['mean_loss'] is None and result['gates'] is None


def test_cpu_wall_budget_is_forwarded_to_driver_and_export(tmp_path, monkeypatch):
    from types import SimpleNamespace
    _, scope = cpu_scope({'status': 'PREPARED_NOT_KAGGLE_VERIFIED'})
    assert scope['MAX_WALL_SECONDS'] == 14400
    scope['MAX_WALL_SECONDS'] = 7200
    scope['prepare_source'] = lambda *args: 'b' * 40
    scope['setup_environment'] = lambda *args: ('python-fixture', {})
    calls = []
    scope['subprocess'] = SimpleNamespace(run=lambda command, **kwargs: calls.append(command))
    # A preflight with no producer evidence cannot assert a full result, but
    # still exports the actual budget and the command supplied to the driver.
    with pytest.raises(RuntimeError, match='Strict driver output'):
        scope['run_experiment'](tmp_path, tmp_path, 'preflight', 'budget-fixture', {})
    output = tmp_path / 'budget-fixture'
    assert len(calls) == 1
    command = calls[0]
    assert command[command.index('--max-wall-seconds') + 1] == '7200'
    result = json.loads((output / 'r18-summary.json').read_bytes())
    assert result['runtime']['max_wall_seconds'] == 7200
    assert result['runtime']['workers'] == 1 and result['runtime']['retries'] == 0


def test_stopped_pilot_labels_competition_notebook_research_only(tmp_path, monkeypatch):
    monkeypatch.setattr(builder.base, "_source_revision", lambda unused: ("a" * 40, False))
    reference = {'decision': 'STOP_R18_PILOT_REGRESSION_OR_NO_GAIN', 'source_sha': 'b' * 40}
    manifest = builder.build(tmp_path / 'rejected', pilot_reference=reference)
    assert manifest['status'] == 'RESEARCH_ONLY_PILOT_REJECTED'
    notebook = json.loads((tmp_path / 'rejected' / manifest['notebook']).read_bytes())
    prose = ''.join(''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'markdown')
    assert 'RESEARCH_ONLY_PILOT_REJECTED' in prose
    assert 'STOP_R18_PILOT_REGRESSION_OR_NO_GAIN' in prose
    assert 'RESEARCH_ONLY_PILOT_REJECTED' in (tmp_path / 'rejected' / 'UPLOAD.md').read_text()
    assert manifest['dev_small_reference']['status'] == 'NOT_RUN'
    assert manifest['kaggle_score'] is None


def test_actual_m34_adapter_stderr_diagnostics_preserve_actions_and_gateway_wiring(tmp_path, monkeypatch, capsys):
    """Synthetic adapter wiring; NOT an official gateway execution."""
    import sys
    from types import ModuleType, SimpleNamespace
    monkeypatch.setattr(builder.base, '_source_revision', lambda unused: ('a' * 40, False))
    manifest = builder.build(tmp_path / 'adapter')
    notebook = json.loads((tmp_path / 'adapter' / manifest['notebook']).read_bytes())
    server_runs = []
    class GatewayPolicy:
        pass
    class Server:
        def __init__(self, policy_class):
            self.policy_class = policy_class
        def run(self, **kwargs):
            server_runs.append((self.policy_class, kwargs))
    module = ModuleType('kaggle_evaluation')
    module.smart_buildings_inference_server = SimpleNamespace(Policy=GatewayPolicy,
                                                              SmartBuildingsInferenceServer=Server)
    monkeypatch.setitem(sys.modules, 'kaggle_evaluation', module)
    scope = {'DATA_ROOT': tmp_path}
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code' and cell['id'] != 'bootstrap':
            exec(''.join(cell['source']), scope)
    adapter = scope['SubmissionPolicy']
    assert server_runs == [(adapter, {'competition_data_folder': str(tmp_path)})]
    parent = scope['Team3OccupancyRearmPolicy']
    real_get_action = parent.get_action
    calls = []
    def counted(self, obs):
        calls.append(self)
        return real_get_action(self, obs)
    monkeypatch.setattr(parent, 'get_action', counted)
    meta, obs, _ = _layout([[1, 2, 3]], different_normalizers=True)
    reference, actual = Team3OccupancyRearmPolicy(meta), adapter(meta)
    for policy in (reference, actual):
        policy.count_1, policy.count_2 = 3., 2.
        policy.leaving = True
        policy.departures[:] = 1
        policy.released[:] = True
    obs[actual.count_col] = 3.
    for k in (1, 2, 287, 288, 2016, 8640):
        actual._r18_gateway_action_calls = k - 1
        before = len(calls)
        _assert_same_action(reference.get_action(obs), actual.get_action(obs))
        assert len(calls) == before + 1
        output = capsys.readouterr()
        assert output.out == ''
        if k in (1, 288, 2016, 8640):
            lines = output.err.splitlines()
            assert len(lines) == 1 and lines[0].startswith('R18_DIAG ')
            payload = json.loads(lines[0][len('R18_DIAG '):])
            assert payload == {'k': k, 'policy': 'team3_occupancy_rearm_r18', 'nz': 3,
                'has_count': True, 'has_now': True, 'rearm_events': actual.r18_rearm_events,
                'released_zone_steps': actual.r18_released_zone_steps}
        else:
            assert output.err == ''
    class BrokenStderr:
        def write(self, text):
            raise OSError('synthetic logging failure')
        def flush(self):
            raise OSError('synthetic logging failure')
    actual._r18_gateway_action_calls = 287
    with monkeypatch.context() as patch:
        patch.setattr(sys, 'stderr', BrokenStderr())
        before = len(calls)
        _assert_same_action(reference.get_action(obs), actual.get_action(obs))
        assert len(calls) == before + 1
