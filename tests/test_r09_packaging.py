import ast
from unittest.mock import patch
import numpy as np
import pytest
from team_tools.run_nmindui_r09 import valid_prestart
from team_tools import build_r09_milestone as builder
from team_tools import build_kaggle_r09_cpu as cpu
from team.research.nmindui_20261209.zonal_prestart import Team3ZonalPrestartPolicy
from test_nmindui_pressure_trim import _layout,_assert_same_action


def counters():
    return dict(r09_flag_enabled=1,r09_zone_count=4,r09_decisions=288,r09_preheat_steps=24,
                r09_changed_steps=12,r09_delayed_zone_steps=36,r09_target_errors=0)


def test_diagnostic_contract_rejects_errors_disabled_flag_and_impossible_counts():
    assert valid_prestart(counters(),288)
    for key,value in [('r09_flag_enabled',0),('r09_target_errors',1),('r09_changed_steps',25),
            ('r09_delayed_zone_steps',97),('r09_preheat_steps',289),('r09_zone_count',0),
            ('r09_decisions',True),('r09_decisions',287)]:
        d=counters();d[key]=value;assert not valid_prestart(d,288),(key,value)


def test_self_contained_executable_policy_matches_source_actions(tmp_path):
    builder.build(tmp_path/'milestone')
    import json
    notebook=json.loads(next((tmp_path/'milestone').glob('*.ipynb')).read_text(encoding='utf-8'))
    namespace={}
    for cell in notebook['cells']:
        if cell['cell_type']=='code':
            code=''.join(cell['source']);ast.parse(code)
            if cell['id'] not in ('bootstrap','official-server'):exec(code,namespace)
    embedded=namespace['Team3ZonalPrestartPolicy']
    meta,obs,_=_layout([[1,2],[3]])
    a,b=Team3ZonalPrestartPolicy(meta),embedded(meta)
    a.k=b.k=264;obs[a.now_col]=0.;obs[0]=275.;obs[1:3]=294.5
    for _ in range(4):_assert_same_action(a.get_action(obs),b.get_action(obs))
    assert a.r09_changed_steps>0


def test_cpu_helpers_compile_with_r09_policy_and_original_full_gates():
    nb=cpu.make_notebook({'status':'NOT_RUN_ON_KAGGLE'})
    for c in nb['cells']:
        if c['cell_type']=='code':ast.parse(''.join(c['source']))
    scope={}
    for c in nb['cells']:
        if c['id'] in ('settings','helpers'):exec(''.join(c['source']),scope)
    assert scope['POLICIES']==('team3_flow_pressure_r04','team3_zonal_prestart_r09')
    assert scope['MODE']=='full'
