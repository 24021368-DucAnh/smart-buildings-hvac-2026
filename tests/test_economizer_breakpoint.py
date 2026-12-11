"""R12 candidate conservation, restoration and submission equivalence."""

import json

import numpy as np
import pytest

from team.research.nmindui_20261209.economizer_breakpoint import Team3EconomizerBreakpointPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout, _dispatch_args


def test_continuous_mixing_point_is_selected_within_ventilation_cap():
    meta,_,_ = _layout([[1,2,3]])
    policy = Team3EconomizerBreakpointPolicy(meta)
    args = list(_dispatch_args())
    args[1] = np.full(3,297.1)
    args[5] = args[1].copy()
    args[6] = 287.
    old = policy.grid_p,policy.grid_s,policy.grid_r
    plan = policy._dispatch(*args)
    assert policy.breakpoint_selected_plans == 1
    assert 0. < plan['recirc'] < .7
    assert not np.isclose(plan['recirc'],policy.RECIRCULATIONS).any()
    assert plan['recirc']*297.1+(1-plan['recirc'])*287. == pytest.approx(plan['setpoint'])
    for a,b in zip(old,(policy.grid_p,policy.grid_s,policy.grid_r)):
        assert a is b


def test_original_rows_remain_and_new_rows_balance_mixed_air(monkeypatch):
    meta,_,_ = _layout([[1,2,3]])
    policy = Team3EconomizerBreakpointPolicy(meta)
    old = tuple(a.copy() for a in (policy.grid_p,policy.grid_s,policy.grid_r))
    count = old[0].size
    def capture(self,*args):
        for original,extended in zip(old,(self.grid_p,self.grid_s,self.grid_r)):
            np.testing.assert_array_equal(original,extended[:count])
        back = float(np.mean(args[1]))
        np.testing.assert_allclose(self.grid_r[count:]*back+(1-self.grid_r[count:])*args[6],
                                   self.grid_s[count:],rtol=0,atol=1e-10)
        assert np.all((self.grid_r[count:]>0)&(self.grid_r[count:]<.7))
        return {'run':0}
    monkeypatch.setattr(Team3FlowPreservingPressurePolicy,'_dispatch',capture)
    args = list(_dispatch_args())
    args[1] = np.full(3,297.1)
    args[6] = 287.
    policy._dispatch(*args)
    assert policy.breakpoint_added_rows > 0


def test_grid_is_restored_when_dispatch_raises(monkeypatch):
    meta,_,_ = _layout([[1,2,3]])
    policy = Team3EconomizerBreakpointPolicy(meta)
    old = policy.grid_p,policy.grid_s,policy.grid_r
    def fail(*args):
        raise RuntimeError('dispatch failed')
    monkeypatch.setattr(Team3FlowPreservingPressurePolicy,'_dispatch',fail)
    args=list(_dispatch_args())
    args[1]=np.full(3,297.1)
    args[6]=287.
    with pytest.raises(RuntimeError,match='dispatch failed'):
        policy._dispatch(*args)
    for a,b in zip(old,(policy.grid_p,policy.grid_s,policy.grid_r)):
        assert a is b


def test_flag_off_preserves_r04_actions_through_reset():
    meta,obs,_ = _layout([[1,2,3],[4,5]])
    base = Team3FlowPreservingPressurePolicy(meta)
    policy = Team3EconomizerBreakpointPolicy(meta,breakpoint_enabled=False)
    for _ in range(2):
        base.reset()
        policy.reset()
        for _ in range(8):
            a,b = base.get_action(obs),policy.get_action(obs)
            for key in a:
                np.testing.assert_array_equal(a[key],b[key])
        assert policy.breakpoint_evaluations == 0


def test_embedded_policy_matches_local_and_activates(tmp_path):
    manifest = builder.build(tmp_path/'package',policy='r12')
    notebook = json.loads((tmp_path/'package'/manifest['notebook']).read_bytes())
    scope={}
    for cell in notebook['cells']:
        if cell['cell_type']=='code' and cell['id'] not in ('bootstrap','official-server'):
            exec(compile(''.join(cell['source']),cell['id'],'exec'),scope)
    meta,obs,_ = _layout([[1,2,3]])
    local,embedded = Team3EconomizerBreakpointPolicy(meta),scope['Team3EconomizerBreakpointPolicy'](meta)
    obs[local.temp_col] = 297.1
    obs[local.outside_col] = 287.
    for _ in range(12):
        a,b = local.get_action(obs),embedded.get_action(obs)
        for key in a:
            np.testing.assert_array_equal(a[key],b[key])
    assert local.breakpoint_evaluations > 0
    assert local.stats.get('guarded_steps',0) == 0
