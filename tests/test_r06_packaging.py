"""R06 producer, guard and packaging contracts; user executes these tests."""
import ast
import json
from pathlib import Path
from zipfile import ZipFile
import pytest
from team_tools import run_nmindui_r06 as runner
from team_tools import build_kaggle_r06_cpu as builder
from team_tools import build_r06_milestone as submission
from team_tools import run_nmindui_pressure as core


def diagnostic():
    return {k: 0 for k in (*runner.COUNT_KEYS, *runner.INCREASE_KEYS)}


def test_guard_fails_closed_on_missing_boolean_nan_and_increases():
    assert runner.valid_guard(diagnostic())
    for key in (*runner.COUNT_KEYS, *runner.INCREASE_KEYS):
        d = diagnostic(); del d[key]
        assert not runner.valid_guard(d)
        d = diagnostic(); d[key] = True
        assert not runner.valid_guard(d)
    for value in (1e-15, float('nan'), float('inf'), -1.):
        d = diagnostic(); d[runner.INCREASE_KEYS[0]] = value
        assert not runner.valid_guard(d)
    d = diagnostic(); d['off_to_on'] = 1
    assert not runner.valid_guard(d)
    d = diagnostic(); d['r06_accepted'] = 1
    assert not runner.valid_guard(d)


def test_runner_profile_restores_on_error_and_pins_helper():
    old = {k: getattr(core, k) for k in ('POLICIES', 'HELPER', 'EXTRA_SOURCE', '_report')}
    with pytest.raises(RuntimeError):
        with runner.configured_core():
            assert core.POLICIES == runner.POLICIES
            assert core.HELPER == 'team.evaluate_nmindui_r06'
            assert all(p in core.EXTRA_SOURCE for p in runner.EXTRA_SOURCE)
            raise RuntimeError('restore')
    assert all(getattr(core, k) is v for k, v in old.items())


def test_report_requires_component_guard_independently():
    def base_report(*unused):
        return {'gates': {k: True for k in runner.GATE_KEYS if k != 'component_guard'},
                'rows': [{'candidate': {'diagnostics': diagnostic()}}]}
    report = runner._report(base_report, None, None, None, None)
    assert report['status'] == 'ELIGIBLE_FOR_REVIEW'
    def bad(*unused):
        r = base_report(); r['rows'][0]['candidate']['diagnostics']['off_to_on'] = 1
        return r
    assert runner._report(bad, None, None, None, None)['status'] == 'KEEP_R04'


def test_notebook_requires_exact_boolean_gate_membership():
    nb = builder.make_notebook({'source_sha': '0'*40})
    helpers = ''.join(next(c['source'] for c in nb['cells'] if c['id'] == 'helpers'))
    assert f'set({tuple(sorted(runner.GATE_KEYS))!r})' in helpers
    assert 'all(type(value) is bool for value in gates.values())' in helpers
    assert 'team_tools.run_nmindui_r06' in helpers
    assert '.r06-work' in helpers
    for cell in nb['cells']:
        if cell['cell_type'] == 'code':
            ast.parse(''.join(cell['source']))


def test_submission_embeds_five_sources_and_keeps_r04_default(tmp_path):
    base = submission.build(tmp_path/'base')
    assert base['control_sha256'] == '00b5286ab45d75d1660f14bde9698920aca121fccaacfcbfa770d5002cd7e687'
    candidate = submission.build(tmp_path/'r06', policy='r06')
    assert candidate['selected_policy'] == 'Team3ComponentGuardPolicy'
    assert candidate['kaggle_score'] is None
    assert candidate['dev_small_reference']['status'] == 'NOT_RUN'
    assert [Path(r['path']).name for r in candidate['sources']] == [
        'nmindui_original.py','policy.py','pressure_trim.py','rank_trim.py','guarded_rank.py']
    nb = json.loads((tmp_path/'r06'/candidate['notebook']).read_text(encoding='utf-8'))
    for c in nb['cells']:
        if c['cell_type'] == 'code':
            module = ast.parse(''.join(c['source']))
            assert not any(isinstance(n, ast.ImportFrom) and n.level for n in ast.walk(module))
    assert nb['metadata']['kaggle']['isInternetEnabled'] is False


def test_archive_pins_every_r06_dependency(tmp_path):
    m = builder.build(tmp_path/'research')
    assert m['protocol']['policies'] == runner.POLICIES
    with ZipFile(tmp_path/'research'/m['source_zip']) as archive:
        import hashlib
        assert set(m['r06_source_sha256']) == set(builder.R06_SOURCES)
        for name, digest in m['r06_source_sha256'].items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == digest


def test_auditor_rejects_guard_violation_after_provenance_verification():
    from types import SimpleNamespace
    from team_tools import audit_r06_results as audit
    from team_tools.benchmark import BenchmarkError
    d = diagnostic()
    d.update(occupancy_ahu_on_steps=0, occupancy_ahu_off_steps=1,
             on_plans=0, eligible_plans=0, trimmed_plans=0,
             modeled_fan_Wh_before=0., modeled_fan_Wh_after=0., max_flow_relative_error=0.)
    job = SimpleNamespace(directory=Path('case'), policy=runner.CANDIDATE)
    def verified(*args):
        return {'diagnostics': d}, {}
    assert audit.verify_diagnostic_arm(verified, job)[0]['diagnostics'] is d
    d['r06_max_fan_increase'] = 1e-15
    with pytest.raises(BenchmarkError, match='component guard'):
        audit.verify_diagnostic_arm(verified, job)
