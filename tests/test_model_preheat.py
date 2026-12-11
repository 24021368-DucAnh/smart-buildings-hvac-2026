"""R19 terminal-model checks and unchanged-control boundaries."""

import json

import numpy as np
import pytest

from team.research.nmindui_20261209.model_preheat import (
    Team3ModelPreheatPolicy, preheat_lower_target,
)
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout


def test_target_reaches_terminal_band_against_independent_matrix_model():
    temperature=np.array([286.,290.,292.])
    mass=np.array([284.,286.,291.])
    gain=np.array([.0005,.001,.0008])
    coupling=np.array([500.,800.,1000.])
    load=np.array([-500.,200.,100.])
    target=np.array([294.,294.,294.])
    originals=[v.copy() for v in (temperature,mass,gain,coupling,load,target)]
    beta,steps=.022,12
    first=preheat_lower_target(temperature,mass,gain,coupling,load,target,steps,beta)
    heat=((1+gain*coupling)*first-temperature)/gain-coupling*mass-load
    assert np.all(heat>0.)
    for z in range(3):
        denominator=1+gain[z]*coupling[z]
        a,b,c=1/denominator,gain[z]*coupling[z]/denominator,gain[z]/denominator
        matrix=np.array([[a,b,c*(load[z]+heat[z])],
                         [beta*a,1-beta+beta*b,beta*c*(load[z]+heat[z])],
                         [0.,0.,1.]])
        end=np.linalg.matrix_power(matrix,steps)@np.array([temperature[z],mass[z],1.])
        assert end[0]==pytest.approx(target[z],abs=1e-10)
    for actual,original in zip((temperature,mass,gain,coupling,load,target),originals):
        np.testing.assert_array_equal(actual,original)


def test_cold_mass_requires_more_initial_heat_and_natural_warming_needs_none():
    args=(np.array([290.]),np.array([290.]),np.array([.001]),np.array([800.]),
          np.array([0.]),np.array([294.]),12,.022)
    warm=preheat_lower_target(*args)
    cold=preheat_lower_target(args[0],np.array([280.]),*args[2:])
    warm_heat=((1+args[2]*args[3])*warm-args[0])/args[2]-args[3]*args[1]
    cold_heat=((1+args[2]*args[3])*cold-args[0])/args[2]-args[3]*280.
    assert cold_heat[0]>warm_heat[0]
    first=preheat_lower_target(np.array([294.]),np.array([294.]),args[2],args[3],
                               np.array([1000.]),args[5],12,.022)
    assert first[0]==pytest.approx((294.+.001*(800.*294.+1000.))/1.8)


@pytest.mark.parametrize('bad', ['gain','mass','steps','beta'])
def test_invalid_models_are_rejected(bad):
    args=[np.array([290.]),np.array([285.]),np.array([.001]),np.array([800.]),
          np.array([0.]),np.array([294.]),12,.022]
    args[{'gain':2,'mass':1,'steps':6,'beta':7}[bad]]={
        'gain':np.array([-1.]),'mass':np.array([np.nan]),'steps':0,'beta':1.}[bad]
    with pytest.raises(ValueError): preheat_lower_target(*args)


def test_changes_only_heating_low_targets_during_existing_preheat():
    meta,obs,_=_layout([[1,2,3]])
    base,policy=Team3FlowPreservingPressurePolicy(meta),Team3ModelPreheatPolicy(meta)
    obs[policy.now_col]=0.
    estimate=np.array([286.,296.,300.])
    policy.mass=np.array([280.,296.,300.])
    original=base._targets(obs,estimate,5.,0)
    result=policy._targets(obs,estimate,5.,0)
    assert result[3] and original[3]
    assert result[0][0]!=original[0][0]
    np.testing.assert_array_equal(result[0][1:],original[0][1:])
    np.testing.assert_array_equal(result[1],original[1])
    assert policy.preheat_model_steps==1
    assert np.all(result[0]>=policy.comfort[0]-policy.SETBACK_COLD)
    assert np.all(result[0]<result[1])
    policy.reset()
    assert policy.preheat_model_steps==policy.preheat_model_skips==0


@pytest.mark.parametrize('now,hour', [(1.,6.2),(0.,0.)])
def test_occupied_and_idle_night_targets_remain_identical(now,hour):
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3FlowPreservingPressurePolicy(meta),Team3ModelPreheatPolicy(meta)
    obs[b.now_col]=now
    b.mass=np.full(3,280.)
    x,y=a._targets(obs,np.full(3,286.),hour,0),b._targets(obs,np.full(3,286.),hour,0)
    for left,right in zip(x,y):np.testing.assert_array_equal(left,right)
    assert b.preheat_model_steps==0


def test_invalid_model_keeps_r04_targets_without_guarded_action_fallback():
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3FlowPreservingPressurePolicy(meta),Team3ModelPreheatPolicy(meta)
    obs[b.now_col]=0.
    b.mass=np.full(3,280.);b.gain[0]=np.nan
    x,y=a._targets(obs,np.full(3,286.),5.,0),b._targets(obs,np.full(3,286.),5.,0)
    for left,right in zip(x,y):np.testing.assert_array_equal(left,right)
    assert b.preheat_model_skips==1 and b.stats.get('guarded_steps',0)==0


def test_disabled_actions_match_r04_through_resets():
    meta,obs,_=_layout([[1,2,3],[4,5]])
    a,b=Team3FlowPreservingPressurePolicy(meta),Team3ModelPreheatPolicy(meta,model_preheat_enabled=False)
    obs[b.now_col]=0.
    for _ in range(2):
        a.reset();b.reset();a.k=b.k=276
        for _ in range(8):
            x,y=a.get_action(obs),b.get_action(obs)
            for key in x:
                assert x[key].dtype==y[key].dtype and x[key].shape==y[key].shape
                assert x[key].tobytes()==y[key].tobytes()
        assert b.preheat_model_steps==0


def test_embedded_policy_actions_match_local_and_activate(tmp_path):
    manifest=builder.build(tmp_path/'package',policy='r19')
    notebook=json.loads((tmp_path/'package'/manifest['notebook']).read_bytes())
    scope={}
    for cell in notebook['cells']:
        if cell['cell_type']=='code' and cell['id'] not in ('bootstrap','official-server'):
            exec(compile(''.join(cell['source']),cell['id'],'exec'),scope)
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3ModelPreheatPolicy(meta),scope['Team3ModelPreheatPolicy'](meta)
    obs[a.now_col]=0.;obs[a.count_col]=0.;obs[a.temp_col]=286.
    a.k=b.k=276
    for _ in range(8):
        x,y=a.get_action(obs),b.get_action(obs)
        for key in x:assert x[key].tobytes()==y[key].tobytes()
    assert a.preheat_model_steps>0 and a.stats.get('guarded_steps',0)==0


def test_evaluator_registration_and_scoped_runner_source_pins():
    from team import evaluate_nmindui_r19 as evaluator
    from team_tools import run_nmindui_pressure as core
    from team_tools.run_nmindui_r19 import configured_core
    original=(core.BASELINE,core.CANDIDATE,core.HELPER,core.EXTRA_SOURCE)
    assert evaluator.POLICY_MAP.keys()=={'team3_flow_pressure_r04','team3_model_preheat_r19'}
    with configured_core():
        assert core.CANDIDATE==Team3ModelPreheatPolicy.name
        assert core.HELPER==evaluator.HELPER
        assert 'team/evaluate_nmindui_r19.py' in core.EXTRA_SOURCE
        assert 'team_tools/run_nmindui_r19.py' in core.EXTRA_SOURCE
        assert "runpy.run_module('team.evaluate_nmindui_r19'" in core.BOOTSTRAP
    assert (core.BASELINE,core.CANDIDATE,core.HELPER,core.EXTRA_SOURCE)==original


def test_r21_never_raises_heating_targets_and_keeps_occupied_targets():
    from team.research.nmindui_20261209.model_preheat import Team3ConservativePreheatPolicy
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3FlowPreservingPressurePolicy(meta),Team3ConservativePreheatPolicy(meta)
    obs[b.now_col]=0.;b.mass=np.array([280.,280.,295.])
    temperature=np.array([286.,292.,295.])
    x,y=a._targets(obs,temperature,5.,0),b._targets(obs,temperature,5.,0)
    assert np.all(y[0]<=x[0]) and np.any(y[0]<x[0])
    assert b.preheat_raised_zone_steps==0 and b.preheat_lowered_zone_steps>0
    np.testing.assert_array_equal(x[1],y[1])
    obs[b.now_col]=1.
    x,y=a._targets(obs,temperature,6.2,0),b._targets(obs,temperature,6.2,0)
    for left,right in zip(x,y):np.testing.assert_array_equal(left,right)


def test_r21_embedded_actions_match_lower_only_local_policy(tmp_path):
    from team.research.nmindui_20261209.model_preheat import Team3ConservativePreheatPolicy
    m=builder.build(tmp_path/'package',policy='r21')
    n=json.loads((tmp_path/'package'/m['notebook']).read_bytes());scope={}
    for c in n['cells']:
        if c['cell_type']=='code' and c['id'] not in ('bootstrap','official-server'):
            exec(compile(''.join(c['source']),c['id'],'exec'),scope)
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3ConservativePreheatPolicy(meta),scope['Team3ConservativePreheatPolicy'](meta)
    obs[a.now_col]=0.;obs[a.count_col]=0.;obs[a.temp_col]=292.
    for p in (a,b):p.k=276;p.mass=np.full(3,280.);p.lead_scale=4.
    for _ in range(8):
        x,y=a.get_action(obs),b.get_action(obs)
        for key in x:assert x[key].tobytes()==y[key].tobytes()
    assert a.preheat_lowered_zone_steps>0 and a.preheat_raised_zone_steps==0
    assert a.stats.get('guarded_steps',0)==0
