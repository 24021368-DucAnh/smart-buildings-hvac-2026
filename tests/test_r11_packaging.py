"""R11 notebook replay and CPU export contracts; no simulator execution."""
import ast
from copy import deepcopy
import hashlib
import json

import numpy as np
import pytest

from team_tools import build_r11_milestone as builder
from team_tools import build_kaggle_r11_cpu as cpu
from team_tools import audit_r11_results as audit
from team_tools import run_nmindui_r11 as runner
from team.research.nmindui_20261209.airflow_redispatch import Team3PostTrimRedispatchPolicy
from test_nmindui_pressure_trim import _layout, _assert_same_action


def test_embedded_policy_replays_heating_witness_and_normal_actions(tmp_path):
    manifest = builder.build(tmp_path / 'milestone')
    assert manifest['status'] == 'EXPERIMENTAL_PILOT_BELOW_PROGRESSION_GATE'
    assert manifest['milestone'] == 'R11_M21_20261211'
    assert manifest['selected_policy'] == 'Team3PostTrimRedispatchPolicy'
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
    embedded = namespace['Team3PostTrimRedispatchPolicy']
    meta, _, _ = _layout([list(range(1, 40))])
    a, b = Team3PostTrimRedispatchPolicy(meta), embedded(meta)
    temp = np.full(39, 294.1); temp[0] = 280.
    args = (np.arange(39), temp, np.full(39, 294.1), np.full(39, 296.9),
            np.zeros(39), temp.copy(), 260., 332., np.full(39, 2.), True)
    expected, actual = a._dispatch(*args), b._dispatch(*args)
    for key in expected:
        np.testing.assert_array_equal(actual[key], expected[key])
    assert a.r11_refined_plans == b.r11_refined_plans == 1
    assert sum(actual['coil']) == pytest.approx(71191.67364340406)
    for layout in ([[1, 2], [3]], [list(range(1, 40))]):
        meta, obs, _ = _layout(layout, different_normalizers=True)
        a, b = Team3PostTrimRedispatchPolicy(meta), embedded(meta)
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


def test_milestone_cannot_replace_the_audited_pilot_reference(tmp_path):
    with pytest.raises(ValueError, match='pilot reference differs'):
        builder.build(tmp_path / 'misleading', pilot_reference={'decision': 'VALIDATED'})
    assert not (tmp_path / 'misleading').exists()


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
                    source_zip='r11-source.zip.bin', notebook='kaggle-r11-cpu.ipynb',
                    runner_module='team_tools.run_nmindui_r11',
                    protocol={'policies': list(runner.POLICIES)})
    notebook, scope = cpu_scope(manifest)
    assert scope['MODE'] == 'full'
    assert scope['POLICIES'] == ('team3_flow_pressure_r04', 'team3_posttrim_redispatch_r11')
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
                  r11_contract_review_precondition={'source_sha': 'b' * 40})
    index = {'attempts': [{**job, 'status': 'VERIFIED'} for job in jobs]}
    for name, value in (('driver.json', driver), ('report.json', report), ('index.json', index)):
        cpu.base.write_json(tmp_path / name, value)
    def summarize():
        return scope['summarize'](tmp_path, {}, 'b' * 40, {}, 'full', 8640, prefix, 1., 'driver', None)
    result = summarize()
    assert result['status'] == 'VERIFIED_FULL'
    assert result['r11_contract_review_precondition'] == report['r11_contract_review_precondition']
    mutations = [lambda g: g.pop('posttrim_redispatch_contract'),
                 lambda g: g.update(posttrim_redispatch_contract=1), lambda g: g.update(extra=True)]
    for mutate in mutations:
        bad = deepcopy(report); mutate(bad['gates'])
        (tmp_path / 'report.json').write_bytes(builder.base._json_bytes(bad))
        result = summarize()
        assert result['status'] == 'FAILED_VALIDATION'
        assert result['mean_loss'] is None and result['gates'] is None
