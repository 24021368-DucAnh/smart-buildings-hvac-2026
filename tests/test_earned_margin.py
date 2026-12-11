"""R20 settled-zone adaptation, conservative boundaries and packaging."""

import json

import numpy as np
import pytest

from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout


def test_clean_rooms_earn_bounded_relaxation_and_violation_removes_credit():
    meta,obs,_=_layout([[1,2,3]])
    base,p=Team3FlowPreservingPressurePolicy(meta),Team3EarnedMarginPolicy(meta)
    temp=np.full(3,295.);p.seen=temp.copy();saved=obs.copy()
    original=base._targets(obs,temp,8.,0)
    for _ in range(120):low,high,_,_=p._targets(obs,temp,8.,0)
    np.testing.assert_allclose(original[0]-low,.04)
    np.testing.assert_allclose(high-original[1],.04)
    assert np.all(low>=p.comfort[0]+.02-1e-12)
    assert np.all(high<=p.comfort[1]-.02+1e-12)
    p.seen[0]=p.comfort[0]-.2
    violated=p._targets(obs,temp,8.,0)
    assert violated[0][0]==original[0][0] and violated[1][0]==original[1][0]
    assert p.margin_credit[0]==pytest.approx(.03)
    p.seen[:]=temp
    estimate=temp.copy();estimate[1]=p.comfort[1]+.2
    p._targets(obs,estimate,8.,0)
    assert p.margin_credit[1]==pytest.approx(.03)
    np.testing.assert_array_equal(obs,saved)
    p.reset();assert not p.margin_credit.any() and p.margin_relax_steps==0


@pytest.mark.parametrize('hour,now',[(6.5,1.),(23.,0.)])
def test_startup_and_night_use_r04_and_clear_credit(hour,now):
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3FlowPreservingPressurePolicy(meta),Team3EarnedMarginPolicy(meta)
    b.seen=np.full(3,295.);b.margin_credit.fill(.04);obs[b.now_col]=now
    x,y=a._targets(obs,b.seen,hour,0),b._targets(obs,b.seen,hour,0)
    for left,right in zip(x,y):np.testing.assert_array_equal(left,right)
    assert not b.margin_credit.any()


def test_released_rooms_keep_r04_setback_and_no_credit():
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3FlowPreservingPressurePolicy(meta),Team3EarnedMarginPolicy(meta)
    for p in (a,b):p.released[0]=True;p.leaving=True
    b.seen=np.full(3,295.);b.margin_credit.fill(.04)
    x,y=a._targets(obs,b.seen,8.,0),b._targets(obs,b.seen,8.,0)
    assert x[0][0]==y[0][0] and x[1][0]==y[1][0]
    assert b.margin_credit[0]==0.


def test_disabled_actions_match_r04_and_enabled_notebook_matches_local(tmp_path):
    m=builder.build(tmp_path/'package',policy='r20')
    n=json.loads((tmp_path/'package'/m['notebook']).read_bytes());scope={}
    for c in n['cells']:
        if c['cell_type']=='code' and c['id'] not in ('bootstrap','official-server'):
            exec(compile(''.join(c['source']),c['id'],'exec'),scope)
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3FlowPreservingPressurePolicy(meta),Team3EarnedMarginPolicy(meta,earned_margin_enabled=False)
    c,d=Team3EarnedMarginPolicy(meta),scope['Team3EarnedMarginPolicy'](meta)
    obs[c.temp_col]=295.
    for _ in range(2):
        for p in (a,b,c,d):p.reset();p.k=24
        for _ in range(120):
            x,y=a.get_action(obs),b.get_action(obs)
            z,w=c.get_action(obs),d.get_action(obs)
            for key in x:
                assert x[key].tobytes()==y[key].tobytes()
                assert z[key].tobytes()==w[key].tobytes()
        assert c.margin_relax_steps>0 and c.margin_relax_max_K<=.04
        assert c.stats.get('guarded_steps',0)==0
