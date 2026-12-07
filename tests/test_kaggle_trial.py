import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pytest
from team_tools.build_kaggle_trial import build, adapter_source


def test_bundle_self_contained_and_no_network_or_local_data(tmp_path):
    result=build(tmp_path/'bundle')
    assert len(result['notebooks'])==2
    for name in result['notebooks']:
        n=json.loads((tmp_path/'bundle'/name).read_text(encoding='utf-8'))
        assert n['metadata']['kaggle']['isInternetEnabled'] is False
        code='\n'.join(''.join(c['source']) for c in n['cells'] if c['cell_type']=='code')
        compile(code,name,'exec')
        assert 'SmartBuildingsInferenceServer(TransferPolicy).run(' in code
        assert 'from team.' not in code and 'from smart_buildings.baselines' not in code
        assert 'pip install' not in code and 'read_csv' not in code
        assert all(c.get('outputs',[])==[] for c in n['cells'])
    with pytest.raises(FileExistsError):build(tmp_path/'bundle')


def test_adapter_preserves_action_and_rejects_invalid_output():
    class Base:
        def __init__(self,*a):pass
    class Engine:
        def __init__(self,*a):self.action={'continuous_action':np.array([.2],np.float32),'discrete_action':np.array([1],np.int32)}
        def get_action(self,obs):return self.action
    namespace=dict(np=np,smart_buildings_inference_server=SimpleNamespace(Policy=Base),PIDWaterResetPolicy=Engine)
    exec(adapter_source('safe'),namespace)
    spec={k:SimpleNamespace(shape=(1,),low=np.array([-1 if k=='continuous_action' else 0]),high=np.array([1])) for k in ('continuous_action','discrete_action')}
    policy=namespace['TransferPolicy']({},spec)
    result=policy.get_action(np.zeros(1))
    np.testing.assert_array_equal(result['continuous_action'],policy.engine.action['continuous_action'])
    result['continuous_action'][0]=0
    assert policy.engine.action['continuous_action'][0]==np.float32(.2)
    policy.engine.action['continuous_action'][0]=np.nan
    with pytest.raises(ValueError):policy.get_action(np.zeros(1))


def test_unknown_mode_rejected():
    with pytest.raises(ValueError):adapter_source('unapproved')


@pytest.mark.parametrize('key,value',[('continuous_action',np.array([2.])),('continuous_action',np.zeros(2)),('discrete_action',np.array([.5]))])
def test_adapter_rejects_shape_bounds_and_nonbinary(key,value):
    class Base:
        def __init__(self,*a):pass
    class Engine:
        def __init__(self,*a):pass
        def get_action(self,obs):return {'continuous_action':np.array([0.]),'discrete_action':np.array([1.]),key:value}
    scope=dict(np=np,smart_buildings_inference_server=SimpleNamespace(Policy=Base),PIDWaterResetPolicy=Engine)
    exec(adapter_source('safe'),scope)
    spec={k:SimpleNamespace(shape=(1,),low=0 if k=='discrete_action' else -1,high=1) for k in ('continuous_action','discrete_action')}
    with pytest.raises(ValueError):scope['TransferPolicy']({},spec).get_action(np.zeros(1))


def test_notebook_provenance_does_not_reuse_historical_source_claims(tmp_path):
    result = build(tmp_path / 'bundle')
    for name in result['notebooks']:
        notebook = json.loads((tmp_path / 'bundle' / name).read_text(encoding='utf-8'))
        introduction = ''.join(notebook['cells'][0]['source'])
        assert 'Prepared 26/11/2026' not in introduction
        assert 'numerical source 3dd6b3a' not in introduction
        assert 'G1 NOT APPROVED' not in introduction
        assert notebook['metadata']['project_provenance']['source_sha'] == result['source_sha']


def test_softheat_adapter_changes_only_the_two_approved_zone_parameters():
    class Base:
        def __init__(self, *args):
            pass
    class Engine:
        def __init__(self, *args):
            self.zone_controller = SimpleNamespace(max_heating_damper=.35, zone_reheat_full_k=1.,
                                                   zone_damper_full_k=2., ki=.05, enabled=True)
    namespace = dict(np=np, smart_buildings_inference_server=SimpleNamespace(Policy=Base), MemberAPolicy=Engine)
    exec(adapter_source('candidate_a_softheat'), namespace)
    policy = namespace['TransferPolicy']({}, {})
    assert vars(policy.engine.zone_controller) == dict(max_heating_damper=0., zone_reheat_full_k=2.,
                                                       zone_damper_full_k=2., ki=.05, enabled=True)


def test_softheat_bundle_pins_same_sources_and_explicit_overrides(tmp_path):
    from team_tools.build_kaggle_trial import policy_sources
    result = build(tmp_path / 'softheat', candidate_mode='candidate_a_softheat')
    assert policy_sources('candidate_a_softheat') == policy_sources('candidate_a')
    name = 'smart-buildings-candidate-a-softheat.ipynb'
    notebook = json.loads((tmp_path / 'softheat' / name).read_text())
    assert len(result['notebooks']) == 2
    assert notebook['metadata']['project_provenance']['zone_overrides'] == dict(max_heating_damper=0., zone_reheat_full_k=2.)
    assert notebook['metadata']['kaggle']['isInternetEnabled'] is False
    compile('\n'.join(''.join(c['source']) for c in notebook['cells'] if c['cell_type'] == 'code'), name, 'exec')


def test_checkpoint_ref_requires_full_commit_before_creating_output(tmp_path):
    with pytest.raises(ValueError,match='full commit'):
        build(tmp_path/'bundle',policy_ref='feature/a-zone')
    assert not (tmp_path/'bundle').exists()


def test_explicit_ref_embeds_committed_source_not_dirty_worktree(tmp_path,monkeypatch):
    import subprocess
    import team_tools.build_kaggle_trial as builder
    def git(*args):return subprocess.check_output(['git',*args],cwd=tmp_path)
    git('init','-q')
    names=['smart_buildings/baselines/pid.py','smart_buildings/baselines/pid_plus.py',
        'team/policy/zone_controller.py','team/policy/member_a_policy.py']
    for name in names:
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True)
        imports= 'from smart_buildings.baselines.pid import PIDPolicy\n' if 'pid_plus' in name else ''
        if 'member_a_policy' in name:imports='from smart_buildings.baselines.pid_plus  import PIDWaterResetPolicy\nfrom team.policy.zone_controller import ZoneController\n'
        path.write_text(imports+'VERSION = "committed"\n')
    git('add','.');git('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','synthetic source')
    sha=git('rev-parse','HEAD').decode().strip()
    (tmp_path/names[-1]).write_text('VERSION = "dirty"\n')
    monkeypatch.setattr(builder,'ROOT',tmp_path)
    sources,records=builder.policy_sources('candidate_a',policy_ref=sha)
    assert 'committed' in sources[-1] and 'dirty' not in sources[-1]
    assert records[-1]['source_commit']==sha
    assert records[0]['source_commit']==sha


def test_softheat_with_pinned_source_keeps_manifest_and_overrides(tmp_path):
    import subprocess
    import team_tools.build_kaggle_trial as builder
    pinned = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=builder.ROOT, text=True).strip()
    result = build(tmp_path / 'pinned-softheat', candidate_mode='candidate_a_softheat', policy_ref=pinned)
    name = 'smart-buildings-candidate-a-softheat.ipynb'
    notebook = json.loads((tmp_path / 'pinned-softheat' / name).read_text())
    provenance = notebook['metadata']['project_provenance']
    assert result['candidate_policy_ref'] == provenance['candidate_policy_ref'] == pinned
    assert all(record['source_commit'] == pinned for record in provenance['sources'])
    assert provenance['zone_overrides'] == result['policies']['candidate_a_softheat']['zone_overrides'] == builder.SOFTHEAT_CONFIG
    code = '\n'.join(''.join(cell['source']) for cell in notebook['cells'] if cell['cell_type'] == 'code')
    compile(code, name, 'exec')
