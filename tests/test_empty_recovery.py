"""R13 observed-day gating, preheat ceiling and embedded source checks."""

import json

import numpy as np
import pytest

from team.research.nmindui_20261209.empty_confirm import Team3AdaptiveEmptyConfirmPolicy
from team.research.nmindui_20261209.empty_recovery import Team3EmptyRecoveryPolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout


def test_only_early_confirmed_empty_day_requests_recovery():
    meta,_,_=_layout([[1,2,3]])
    p=Team3EmptyRecoveryPolicy(meta)
    p._finalize_day()
    assert not p.empty_recovery_pending
    p.empty_early_confirmed_today=True
    p.empty_day_had_occupants=True
    p._finalize_day()
    assert not p.empty_recovery_pending
    p.empty_early_confirmed_today=True
    p._finalize_day()
    assert p.empty_recovery_pending
    p.reset()
    assert not p.empty_recovery_pending


def test_cold_recovery_can_start_earlier_without_changing_normal_day():
    meta,obs,_=_layout([[1,2,3]])
    base,policy=Team3AdaptiveEmptyConfirmPolicy(meta),Team3EmptyRecoveryPolicy(meta)
    obs[policy.now_col]=0.
    obs[policy.count_col]=0.
    for p in (base,policy):
        p.lead_scale=4.
    temperature=np.full(3,280.)
    original=base._targets(obs,temperature,2.5,0)
    normal=policy._targets(obs,temperature,2.5,0)
    assert not original[3] and not normal[3]
    np.testing.assert_array_equal(original[0],normal[0])
    policy.empty_recovery_pending=True
    recovery=policy._targets(obs,temperature,2.5,0)
    assert recovery[3]
    assert policy.empty_recovery_preheat_steps==1
    assert policy.LEAD_MAX_HOURS==3.


def test_ceiling_does_not_force_early_start_if_lead_request_is_short():
    meta,obs,_=_layout([[1,2,3]])
    p=Team3EmptyRecoveryPolicy(meta)
    obs[p.now_col]=0.
    obs[p.count_col]=0.
    p.empty_recovery_pending=True
    assert not p._targets(obs,np.full(3,295.),2.5,0)[3]
    assert p.empty_recovery_preheat_steps==0
    obs[p.now_col]=1.
    obs[p.count_col]=1.
    p._targets(obs,np.full(3,295.),6.2,0)
    assert not p.empty_recovery_pending


def test_ceiling_restored_after_target_failure(monkeypatch):
    meta,obs,_=_layout([[1,2,3]])
    p=Team3EmptyRecoveryPolicy(meta)
    p.empty_recovery_pending=True
    obs[p.now_col]=0.
    def fail(*args):
        raise RuntimeError('target failed')
    monkeypatch.setattr(Team3AdaptiveEmptyConfirmPolicy,'_targets',fail)
    with pytest.raises(RuntimeError,match='target failed'):
        p._targets(obs,np.full(3,280.),2.5,0)
    assert p.LEAD_MAX_HOURS==3.


def test_embedded_policy_matches_local_during_early_recovery(tmp_path):
    m=builder.build(tmp_path/'package',policy='r13')
    n=json.loads((tmp_path/'package'/m['notebook']).read_bytes())
    scope={}
    for cell in n['cells']:
        if cell['cell_type']=='code' and cell['id'] not in ('bootstrap','official-server'):
            exec(compile(''.join(cell['source']),cell['id'],'exec'),scope)
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3EmptyRecoveryPolicy(meta),scope['Team3EmptyRecoveryPolicy'](meta)
    obs[a.now_col]=0.
    obs[a.count_col]=0.
    obs[a.temp_col]=280.
    for p in (a,b):
        p.k=246
        p.lead_scale=4.
        p.empty_recovery_pending=True
    for _ in range(8):
        x,y=a.get_action(obs),b.get_action(obs)
        for key in x:
            np.testing.assert_array_equal(x[key],y[key])
    assert a.empty_recovery_preheat_steps>0
    assert a.stats.get('guarded_steps',0)==0
