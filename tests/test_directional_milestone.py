import hashlib,json,sys
from types import ModuleType,SimpleNamespace
import numpy as np
from test_nmindui_pressure_trim import _layout
from team_tools import build_directional_milestone as builder
from team.research.nmindui_20261209.directional_buffer import Team3DirectionalBufferPolicy


def test_embedded_policy_adapter_matches_repo_and_binds_sources(tmp_path,monkeypatch):
    output=tmp_path/'candidate';m=builder.build(output,'STOP_NO_PROMOTION');raw=(output/m['notebook']).read_bytes();n=json.loads(raw)
    assert m['notebook_sha256']==hashlib.sha256(raw).hexdigest()
    codes=[''.join(c['source']) for c in n['cells'] if c['cell_type']=='code']
    assert m['control_sha256']==hashlib.sha256((json.dumps(codes,ensure_ascii=False,indent=2)+'\n').encode()).hexdigest()
    assert m['research_decision']=='STOP_NO_PROMOTION' and m['kaggle_score'] is None
    for record in m['sources']:
        assert hashlib.sha256((builder.base.ROOT/record['path']).read_bytes()).hexdigest()==record['original_sha256']
    calls=[]
    class FakeServer:
        def __init__(self,policy):self.policy=policy
        def run(self,**kwargs):calls.append((self.policy,kwargs))
    fake=ModuleType('kaggle_evaluation');fake.smart_buildings_inference_server=SimpleNamespace(Policy=type('Base',(),{}),SmartBuildingsInferenceServer=FakeServer)
    monkeypatch.setitem(sys.modules,'kaggle_evaluation',fake);ns={'DATA_ROOT':tmp_path/'data'}
    for cell in n['cells']:
        if cell['cell_type']=='code' and cell['id']!='bootstrap':exec(compile(''.join(cell['source']),cell['id'],'exec'),ns)
    assert len(calls)==1 and calls[0][0] is ns['SubmissionPolicy']
    meta,obs,_=_layout([[1,2,3]],different_normalizers=True)
    p=ns['SubmissionPolicy'](meta,None);r=Team3DirectionalBufferPolicy(meta)
    for _ in range(2):
        p.reset();r.reset()
        for step in range(64):
            a,b=p.get_action(obs),r.get_action(obs)
            for key in a:np.testing.assert_array_equal(a[key],b[key])
        assert p.buffer_mode=='directional' and p.buffer_samples.min()>=48
