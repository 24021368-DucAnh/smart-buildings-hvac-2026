"""Synthetic reporting contracts only; user executes these tests."""
import copy
import json
from pathlib import Path
import pytest
from team_tools import report_r07_results as reporter
from team_tools import report_r05_results as previous
from team_tools.run_nmindui_r07 import COUNT_KEYS,FLOAT_KEYS
from test_report_r05_results import audit_fixture as old_fixture,PRIVATE


def audit_fixture(active=True):
    data=json.loads(json.dumps(old_fixture()).replace('r05-fixture','r07-fixture')
        .replace('r05-results-audit-v1','r07-results-audit-v1')
        .replace('team3_post_trim_rank_r05','team3_demand_water_reset_r07'))
    data['gates'].pop('rank_change_activation')
    data['gates']['water_reset_contract']=True
    pins=data['provenance']['policy_source_sha256']
    pins.pop('team/research/nmindui_20261209/rank_trim.py')
    pins['team/research/nmindui_20261209/water_reset.py']='1'*64
    for case in data['cases']:
        b,c=case['baseline'],case['candidate'];d=c['diagnostics']
        for key in ['rank_evaluations','rank_changed','off_to_on']:d.pop(key)
        d.update({key:0 for key in COUNT_KEYS});d.update({key:0. for key in FLOAT_KEYS})
        d.update(r07_flag_enabled=1,r07_decisions=8640,r07_heating_decisions=10,r07_idle_steps=8630,
            r07_lowered_steps=int(active),r07_target_reduction_k_sum=float(active),r07_max_target_reduction_k=float(active))
        if not active:
            for key in ('total_reward','loss','weighted_comfort_loss','weighted_cost_loss','weighted_carbon_loss',
                        'weighted_loss_totals','raw_component_residual','measured'):
                c[key]=copy.deepcopy(b[key])
            for key in ('delta_loss','delta_weighted_comfort_loss','delta_weighted_cost_loss','delta_weighted_carbon_loss'):case[key]=0.
            case['delta_measured']={key:0. for key in c['measured']}
    if not active:
        m=data['mean'];m['loss'][reporter.CANDIDATE]=m['loss'][reporter.BASELINE]
        m['delta_loss']=m['relative_mean_loss_reduction']=0.
        data['gates']['activation']=data['gates']['relative_mean_loss_reduction']=False
        data['decision']='KEEP_R04'
    return data


def test_valid_report_recomputes_gates_keeps_water_counters_and_strips_private_fields():
    raw=audit_fixture();before=copy.deepcopy(raw)
    report=reporter.validate_audit(raw)
    assert raw==before and PRIVATE not in json.dumps(report)
    assert report['schema']=='r07-results-report-v1' and report['decision']=='ELIGIBLE_FOR_REVIEW'
    assert set(report['gates'])==reporter.GATE_KEYS
    assert report['water_summary']['lowered_steps']==5
    assert report['water_summary']['decisions']==43200


def test_full_no_activation_is_valid_keep_r04_not_a_missing_result():
    report=reporter.validate_audit(audit_fixture(False))
    assert report['decision']=='KEEP_R04' and not report['gates']['activation']
    assert report['mean']['delta_loss']==0


@pytest.mark.parametrize('mutate',[
    lambda a:a.update(status='INCONCLUSIVE'),lambda a:a.update(steps=288),
    lambda a:a.update(verified_arms=8),lambda a:a['cases'].pop(),
    lambda a:a['gates'].update(activation=1),lambda a:a['gates'].update(water_reset_contract=False),
    lambda a:a['mean'].update(delta_loss=1.),
    lambda a:a['cases'][0]['candidate']['diagnostics'].update(r07_capture_errors=1),
    lambda a:a['cases'][0]['candidate']['diagnostics'].update(r07_lowered_steps=True),
    lambda a:a['provenance']['policy_source_sha256'].pop('team/research/nmindui_20261209/water_reset.py'),
])
def test_rejects_incomplete_or_inconsistent_claims(mutate):
    raw=audit_fixture();mutate(raw)
    with pytest.raises(reporter.ReportError):reporter.validate_audit(raw)


def test_helper_profile_restores_after_rejected_input():
    names=('CANDIDATE','REQUIRED_POLICY_FILES','validate_diagnostics')
    before={name:getattr(previous,name) for name in names}
    raw=audit_fixture();raw['cases'][0]['baseline']['loss']=-1
    with pytest.raises(reporter.ReportError):reporter.validate_audit(raw)
    assert all(getattr(previous,name) is value for name,value in before.items())


def test_displayed_target_gap_is_not_a_dev_to_leaderboard_forecast():
    gap=reporter.target_gap('0.00952','0.00938')
    assert gap['absolute_gap']==pytest.approx(.00014)
    assert gap['required_relative_reduction']==pytest.approx(.014705882352941176)
    assert gap['basis']=='DISPLAYED_SCORE_ARITHMETIC_ONLY'
    assert 'predicted_score' not in gap and 'goal_achieved' not in gap
    for bad in ['NaN','Infinity','0','-1']:
        with pytest.raises(reporter.ReportError):reporter.target_gap(bad,'0.00938')


def test_export_freshness_hashes_and_real_schema_without_plot_backend(tmp_path,monkeypatch):
    raw=tmp_path/'audit.json';raw.write_text(json.dumps(audit_fixture()),encoding='utf-8')
    def figures(cases,stage):
        for name in ['loss_delta.png','component_delta.png']:(stage/name).write_bytes(b'PNG_STUB')
    monkeypatch.setattr(reporter,'render_figures',figures)
    assert reporter.main(['--audit',str(raw),'--output',str(tmp_path/'report')])==0
    text=(tmp_path/'report/R07_RESULTS.md').read_text(encoding='utf-8')
    assert 'R07' in text and 'water_reset_contract' in text and '0.00938' in text
    assert PRIVATE not in text and (tmp_path/'report/water_diagnostics.csv').is_file()
    assert reporter.main(['--audit',str(raw),'--output',str(tmp_path/'report')])!=0
