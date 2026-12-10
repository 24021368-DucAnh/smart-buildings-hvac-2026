"""Synthetic R06 report contracts; not competition evidence. User runs tests."""
import copy
import hashlib
import json
from pathlib import Path
import pytest
from team_tools import report_r05_results as previous
from team_tools import report_r06_results as reporter
from test_report_r05_results import audit_fixture as old_fixture, PRIVATE


def audit_fixture(active=True):
    raw = json.dumps(old_fixture(rank_changed=active))
    data = json.loads(raw.replace('r05-fixture', 'r06-fixture')
                     .replace('r05-results-audit-v1', 'r06-results-audit-v1')
                     .replace('team3_post_trim_rank_r05', 'team3_component_guard_r06'))
    data['gates']['component_guard'] = True
    data['provenance']['policy_source_sha256'][
        'team/research/nmindui_20261209/guarded_rank.py'] = '1'*64
    for case in data['cases']:
        d = case['candidate']['diagnostics']
        d.update(r06_accepted=int(active), r06_unrestricted_changes=3,
                 r06_rejected_proposals=2, r06_off_kept=1, r06_eligible_alternatives=4)
        d.update({k: 0. for k in reporter.INCREASE_KEYS})
    return data


def test_valid_report_keeps_guard_fields_and_does_not_mutate_input():
    raw = audit_fixture(); before = copy.deepcopy(raw)
    report = reporter.validate_audit(raw)
    assert raw == before
    assert report['schema'] == 'r06-results-report-v1'
    assert report['decision'] == 'ELIGIBLE_FOR_REVIEW'
    assert set(report['gates']) == reporter.GATE_KEYS
    d = report['cases'][0]['candidate']['diagnostics']
    assert d['r06_accepted'] == 1 and d['r06_rejected_proposals'] == 2
    assert report['guard_summary']['accepted'] == 5
    assert report['guard_summary']['acceptance_rate'] == pytest.approx(5/150)
    assert PRIVATE not in json.dumps(report)


def test_complete_no_rank_change_is_valid_keep_r04():
    report = reporter.validate_audit(audit_fixture(active=False))
    assert report['decision'] == 'KEEP_R04'
    assert not report['gates']['rank_change_activation']
    assert report['guard_summary']['accepted'] == 0


@pytest.mark.parametrize('mutation', [
    lambda d: d.update(off_to_on=1),
    lambda d: d.update(r06_accepted=99),
    lambda d: d.update(r06_unrestricted_changes=True),
    lambda d: d.update(r06_rejected_proposals=99),
    lambda d: d.update(r06_max_zone_coil_increase=1e-15),
    lambda d: d.update(r06_max_zone_miss_increase=float('nan')),
    lambda d: d.pop('r06_off_kept'),
])
def test_rejects_inconsistent_or_missing_guard_diagnostics(mutation):
    raw = audit_fixture(); mutation(raw['cases'][0]['candidate']['diagnostics'])
    with pytest.raises(reporter.ReportError): reporter.validate_audit(raw)


@pytest.mark.parametrize('mutation', [
    lambda a: a.update(schema='r05-results-audit-v1'),
    lambda a: a.update(status='INCONCLUSIVE'),
    lambda a: a.update(verified_arms=8),
    lambda a: a['gates'].pop('component_guard'),
    lambda a: a['gates'].update(component_guard=False),
    lambda a: a['gates'].update(component_guard=1),
    lambda a: a['gates'].update(extra=True),
    lambda a: a['provenance']['policy_source_sha256'].pop(
        'team/research/nmindui_20261209/guarded_rank.py'),
])
def test_rejects_wrong_schema_partial_source_and_gate_claims(mutation):
    raw = audit_fixture(); mutation(raw)
    with pytest.raises(reporter.ReportError): reporter.validate_audit(raw)


def test_profile_restores_old_reporter_after_exception_and_valid_call():
    keys = ('CANDIDATE', 'AUDIT_SCHEMA', 'REQUIRED_POLICY_FILES', 'validate_diagnostics', 'draw_delta_bars')
    old = {k: getattr(previous,k) for k in keys}
    bad = audit_fixture(); bad['cases'][0]['baseline']['loss'] = -1
    with pytest.raises(reporter.ReportError): reporter.validate_audit(bad)
    reporter.validate_audit(audit_fixture())
    assert all(getattr(previous,k) is v for k,v in old.items())
    assert previous.validate_audit(old_fixture())['candidate_policy'] == 'team3_post_trim_rank_r05'


def test_export_portable_outputs_and_refuses_existing_directory(tmp_path, monkeypatch):
    audit = tmp_path/'audit.json'; audit.write_text(json.dumps(audit_fixture()),encoding='utf-8')
    output = tmp_path/'report'
    # Contract test avoids invoking a plot backend. Actual plots require user inspection.
    def figures(cases, stage):
        for name in ('loss_delta.png','component_delta.png'):
            (stage/name).write_bytes(b'PNG_STUB_NOT_ACTUAL_IMAGE')
    monkeypatch.setattr(reporter, 'render_figures', figures)
    assert reporter.main(['--audit',str(audit),'--output',str(output)]) == 0
    assert {p.name for p in output.iterdir()} == {
        'R06_RESULTS.json','R06_RESULTS.md','guard_diagnostics.csv',
        'loss_delta.png','component_delta.png','export_manifest.json'}
    markdown=(output/'R06_RESULTS.md').read_text(encoding='utf-8')
    assert '# R06 DEV-SMALL' in markdown
    assert 'Loss R06' in markdown and 'Loss R05' not in markdown
    assert 'Đề xuất R05 đổi row' in markdown
    assert 'component_guard' in markdown
    assert PRIVATE not in markdown
    manifest=json.loads((output/'export_manifest.json').read_text(encoding='utf-8'))
    assert manifest['input_audit_sha256'] == hashlib.sha256(audit.read_bytes()).hexdigest()
    for name,digest in manifest['files_sha256'].items():
        assert hashlib.sha256((output/name).read_bytes()).hexdigest() == digest
    assert 'r06_rejected_proposals' in (output/'guard_diagnostics.csv').read_text()
    assert reporter.main(['--audit',str(audit),'--output',str(output)]) == 1


def test_duplicate_json_and_nonfinite_values_fail_without_output(tmp_path):
    audit=tmp_path/'audit.json'; output=tmp_path/'out'
    for text in ('{"status":"VERIFIED","status":"VERIFIED"}', '{"value":NaN}'):
        audit.write_text(text,encoding='utf-8')
        assert reporter.main(['--audit',str(audit),'--output',str(output)]) == 1
        assert not output.exists()


def test_failed_render_leaves_no_report_directory(tmp_path, monkeypatch):
    audit=tmp_path/'audit.json'; audit.write_text(json.dumps(audit_fixture()),encoding='utf-8')
    def fail(*args): raise RuntimeError('render failed')
    monkeypatch.setattr(reporter,'render_figures',fail)
    assert reporter.main(['--audit',str(audit),'--output',str(tmp_path/'out')]) == 1
    assert not (tmp_path/'out').exists()


def test_plot_adapter_labels_r06_and_restores_profile(monkeypatch):
    from types import SimpleNamespace
    calls=[]
    monkeypatch.setattr(reporter,'_ORIGINAL_DRAW',lambda *a,**kw:calls.append('drawn'))
    axis=SimpleNamespace(set_xlabel=lambda label:calls.append(label))
    original=previous.draw_delta_bars
    with reporter.configured_reporter():
        previous.draw_delta_bars(axis,[0.],'title')
    assert calls == ['drawn','R06 − R04 per step']
    assert previous.draw_delta_bars is original


def test_move_failure_rolls_back_only_new_report(tmp_path, monkeypatch):
    raw=tmp_path/'audit.json'; raw.write_text(json.dumps(audit_fixture()),encoding='utf-8')
    output=tmp_path/'out'; sentinel=tmp_path/'keep.txt'; sentinel.write_text('keep')
    def figures(cases,stage):
        for name in ('loss_delta.png','component_delta.png'):
            (stage/name).write_bytes(b'PNG_STUB_NOT_ACTUAL_IMAGE')
    monkeypatch.setattr(reporter,'render_figures',figures)
    rename=Path.rename
    calls=[]
    def fail_second(path,target):
        calls.append(path.name)
        if len(calls)==2: raise OSError('move failure')
        return rename(path,target)
    monkeypatch.setattr(Path,'rename',fail_second)
    assert reporter.main(['--audit',str(raw),'--output',str(output)]) == 1
    assert not output.exists()
    assert sentinel.read_text() == 'keep'
