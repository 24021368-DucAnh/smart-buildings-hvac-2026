"""Static contracts and mocked profile checks; no evaluator run."""
import ast,json
from pathlib import Path
import pytest
from team_tools import run_nmindui_r07 as runner
from team_tools import build_kaggle_r07_cpu as builder
from team_tools import build_r07_milestone as submission
from team_tools import run_nmindui_pressure as core


def diagnostic():
    d={k:0 for k in runner.COUNT_KEYS};d.update({k:0. for k in runner.FLOAT_KEYS})
    d.update(r07_flag_enabled=1,r07_decisions=288,r07_heating_decisions=1,r07_idle_steps=287,
             r07_lowered_steps=1,r07_target_reduction_k_sum=1.,r07_max_target_reduction_k=1.)
    return d


def test_water_contract_fails_closed_on_missing_bool_nan_error_or_impossible_count():
    assert runner.valid_reset(diagnostic(),288)
    for key in (*runner.COUNT_KEYS,*runner.FLOAT_KEYS):
        d=diagnostic();d.pop(key);assert not runner.valid_reset(d,288)
        d=diagnostic();d[key]=True;assert not runner.valid_reset(d,288)
    for key,value in [('r07_capture_errors',1),('r07_metadata_errors',1),
                      ('r07_max_target_increase_k',1e-15),('r07_max_predicted_pressure_excess',1e-5),
                      ('r07_target_reduction_k_sum',float('nan')),('r07_lowered_steps',289)]:
        d=diagnostic();d[key]=value;assert not runner.valid_reset(d,288)
    d=diagnostic();d['r07_infeasible_steps']=1
    assert not runner.valid_reset(d,288)  # one heating decision cannot both lower and be infeasible


def test_profile_restores_after_exception_and_has_no_r06_rank_gate():
    old={k:getattr(core,k) for k in ('POLICIES','HELPER','EXTRA_SOURCE','_report','_diagnostics')}
    with pytest.raises(RuntimeError):
        with runner.configured_core():
            assert core.POLICIES==runner.POLICIES
            assert core.HELPER=='team.evaluate_nmindui_r07'
            raise RuntimeError('restore')
    assert all(getattr(core,k) is v for k,v in old.items())
    assert 'rank_change_activation' not in runner.GATE_KEYS


def test_report_uses_water_activation_instead_of_inherited_pressure_trim():
    def original(*args):
        return {'steps':288,'driver_status':'SUCCEEDED_FULL','status':'ELIGIBLE_FOR_REVIEW',
                'rows':[{'candidate':{'diagnostics':diagnostic()}}],
                'gates':{k:True for k in runner.GATE_KEYS if k!='water_reset_contract'}}
    assert runner._report(original,None,None,None,None)['status']=='ELIGIBLE_FOR_REVIEW'
    def inactive(*args):
        r=original();d=r['rows'][0]['candidate']['diagnostics'];d.update(r07_lowered_steps=0,
            r07_target_reduction_k_sum=0.,r07_max_target_reduction_k=0.)
        return r
    r=runner._report(inactive,None,None,None,None)
    assert not r['gates']['activation'] and r['status']=='KEEP_R04'
    def smoke(*args):
        r=original();r.update(driver_status='SUCCEEDED_SMOKE',status='INSUFFICIENT_OPPORTUNITY',gates=None)
        return r
    assert runner._report(smoke,None,None,None,None)['status']=='PREFLIGHT_ONLY'


def test_cpu_notebook_has_exact_boolean_gate_contract_and_r07_names():
    nb=builder.make_notebook({'source_sha':'0'*40})
    helpers=''.join(next(c['source'] for c in nb['cells'] if c['id']=='helpers'))
    assert 'team_tools.run_nmindui_r07' in helpers and '.r07-work' in helpers
    assert f'set({tuple(sorted(runner.GATE_KEYS))!r})' in helpers
    assert 'all(type(value) is bool for value in gates.values())' in helpers
    for c in nb['cells']:
        if c['cell_type']=='code':ast.parse(''.join(c['source']))


def test_competition_notebook_is_self_contained_r07_and_marks_unverified(tmp_path):
    m=submission.build(tmp_path/'new')
    assert m['selected_policy']=='Team3DemandWaterResetPolicy' and m['kaggle_score'] is None
    assert m['status']=='PREPARED_NOT_KAGGLE_VERIFIED'
    assert len(m['sources'])==4
    nb=json.loads((tmp_path/'new'/m['notebook']).read_text(encoding='utf-8'))
    assert nb['metadata']['kaggle']['isInternetEnabled'] is False
    for c in nb['cells']:
        if c['cell_type']=='code':
            tree=ast.parse(''.join(c['source']))
            assert not any(isinstance(n,ast.ImportFrom) and n.level for n in ast.walk(tree))


def test_audit_scope_restores_and_rejects_bad_water_diagnostics():
    from types import SimpleNamespace
    from team_tools import audit_r07_results as audit
    from team_tools.benchmark import BenchmarkError
    job=SimpleNamespace(directory=Path('case'),policy=runner.CANDIDATE,steps=288)
    d=diagnostic();d.update(occupancy_ahu_on_steps=1,occupancy_ahu_off_steps=287,
        on_plans=1,eligible_plans=0,trimmed_plans=0,modeled_fan_Wh_before=1.,
        modeled_fan_Wh_after=1.,max_flow_relative_error=0.)
    verified=lambda *a:({'diagnostics':d},{})
    assert audit.verify_diagnostic_arm(verified,job)[0]['diagnostics'] is d
    d['r07_capture_errors']=1
    with pytest.raises(BenchmarkError,match='water reset'):audit.verify_diagnostic_arm(verified,job)
    inherited=audit.inherited;shared=audit.shared
    before_inherited={k:getattr(inherited,k) for k in ('builder','runner','SUMMARY_MEMBER','configured_audit')}
    before_shared={k:getattr(shared,k) for k in ('SOURCE_SHA','SUMMARY_MEMBER','verify_arm','verify_results')}
    before_core={k:getattr(core,k) for k in ('POLICIES','HELPER','_report','_diagnostics')}
    pins={'source_sha':'a'*40,'source_zip_sha256':'b'*64,'source_manifest_sha256':'c'*64}
    with pytest.raises(RuntimeError):
        with audit.profile():
            assert inherited.runner is runner and inherited.SUMMARY_MEMBER=='r07-summary.json'
            with audit.configured_audit(pins):
                assert shared.SUMMARY_MEMBER=='r07-summary.json' and core.POLICIES==runner.POLICIES
                raise RuntimeError('restore nested audit')
    assert all(getattr(inherited,k) is v for k,v in before_inherited.items())
    assert all(getattr(shared,k) is v for k,v in before_shared.items())
    assert all(getattr(core,k) is v for k,v in before_core.items())


def test_auditor_binds_r07_package_not_old_r06_identity(tmp_path):
    import hashlib
    from team_tools import audit_r07_results as audit
    from team_tools.benchmark import BenchmarkError
    manifest={'source_sha':'a'*40,'source_zip_sha256':'b'*64,'source_zip':builder.SOURCE_NAME,
        'notebook':builder.NOTEBOOK_NAME,'runner_module':builder.RUNNER_MODULE,
        'protocol':{'policies':runner.POLICIES}}
    notebook=builder.base.write_json
    notebook(tmp_path/builder.NOTEBOOK_NAME,builder.make_notebook(manifest))
    manifest['notebook_sha256']=hashlib.sha256((tmp_path/builder.NOTEBOOK_NAME).read_bytes()).hexdigest()
    notebook(tmp_path/'manifest.json',manifest)
    with audit.profile():
        assert audit.inherited.package_pins(tmp_path/'manifest.json')['source_sha']=='a'*40
        manifest['runner_module']='team_tools.run_nmindui_r06'
        notebook(tmp_path/'old.json',manifest)
        with pytest.raises(BenchmarkError):audit.inherited.package_pins(tmp_path/'old.json')


def test_r07_review_reference_is_preserved_and_rejected_if_summary_tampered(tmp_path):
    import io
    from zipfile import ZipFile
    from team_tools import audit_r07_results as audit
    from team_tools.benchmark import BenchmarkError
    review={'source_sha':'a'*40,'status':'REQUIRES_SOURCE_BOUND_USER_TEST_REVIEW',
        'tests':['tests/test_r07_water_reset.py','tests/test_r07_packaging.py','tests/test_nmindui_pressure_trim.py'],
        'execution_by_agent':'NOT_RUN'}
    report={'source_sha':'a'*40,'r07_contract_review_precondition':review}
    data=io.BytesIO()
    with ZipFile(data,'w') as z:z.writestr('raw/report.json',json.dumps(report))
    with ZipFile(io.BytesIO(data.getvalue())) as z:
        delegated=lambda *args:{'status':'VERIFIED'}
        assert audit.verify_results(delegated,z,None,json.dumps(report).encode(),tmp_path)['status']=='VERIFIED'
        with pytest.raises(BenchmarkError):audit.verify_results(delegated,z,None,b'{}',tmp_path)


def test_policy_and_runner_diagnostic_schema_agree():
    from team.research.nmindui_20261209.water_reset import Team3DemandWaterResetPolicy
    assert runner.COUNT_KEYS==Team3DemandWaterResetPolicy.COUNT_KEYS
    assert runner.FLOAT_KEYS==Team3DemandWaterResetPolicy.FLOAT_KEYS
