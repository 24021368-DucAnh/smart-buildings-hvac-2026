"""Check composition against its independently inherited parents."""
import numpy as np
import pytest

from test_nmindui_integration import fixture, assert_action
from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy
from team.research.nmindui_20261209.hydraulic_trim import Team3HydraulicTrimPolicy
from team.research.nmindui_20261209.earned_hydraulic import Team3EarnedHydraulicPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy


@pytest.mark.parametrize('earned,hydraulic,parent', [
    (False,False,Team3FlowPreservingPressurePolicy),
    (True,False,Team3EarnedMarginPolicy),
    (False,True,Team3HydraulicTrimPolicy),
])
@pytest.mark.parametrize('nz',[1,3,12])
def test_independent_flags_preserve_exact_parent(earned,hydraulic,parent,nz):
    meta,obs=fixture(nz)
    candidate=Team3EarnedHydraulicPolicy(meta,earned_margin_enabled=earned,
                                       hydraulic_trim_enabled=hydraulic)
    reference=parent(meta)
    for step in range(96):
        obs[:nz]=295+3*np.sin(step/20)
        a,b=reference.get_action(obs),candidate.get_action(obs)
        for key in a:
            np.testing.assert_array_equal(a[key],b[key])
    assert candidate.stats.get('guarded_steps',0)==0
    candidate.reset()
    assert candidate.earned_margin_enabled==earned
    assert candidate.hydraulic_trim_enabled==hydraulic
    assert candidate.pump_trim_steps==candidate.margin_relax_steps==0


@pytest.mark.parametrize('nz',[1,3,12])
def test_combination_preserves_earned_air_targets_and_observer(nz):
    meta,obs=fixture(nz)
    parent=Team3EarnedMarginPolicy(meta)
    candidate=Team3EarnedHydraulicPolicy(meta)
    untouched=np.ones(candidate.n_continuous,dtype=bool)
    untouched[candidate.valve_slot]=False
    untouched[candidate.pressure_slot[-1]]=False
    rng=np.random.default_rng(20261212+nz)
    for step in range(576):
        obs[:nz]=295+2.5*np.sin(step/100)+rng.normal(0,.01,nz)
        obs[-2]=float(step % 288 < 156)
        obs[-1]=nz if obs[-2] else 0
        obs[nz]=275+10*np.sin(step/170)
        a,b=parent.get_action(obs),candidate.get_action(obs)
        assert_action(b,meta)
        np.testing.assert_array_equal(a['discrete_action'],b['discrete_action'])
        np.testing.assert_array_equal(a['continuous_action'][untouched],b['continuous_action'][untouched])
        np.testing.assert_array_equal(parent.margin_credit,candidate.margin_credit)
        for x,y in zip(parent.applied[-1],candidate.applied[-1]):
            np.testing.assert_array_equal(x,y)
    assert candidate.stats.get('guarded_steps',0)==0
    assert candidate.margin_relax_steps>0 and candidate.pump_trim_steps>0
    candidate.reset()
    fresh=Team3EarnedHydraulicPolicy(meta)
    a,b=candidate.get_action(obs),fresh.get_action(obs)
    for key in a:
        np.testing.assert_array_equal(a[key],b[key])


@pytest.mark.parametrize('args,code',[(['--help'],0),(['--policy','unknown'],2)])
def test_cli_preflight_does_not_need_simulator_startup(args,code):
    import subprocess
    import sys
    from pathlib import Path
    result=subprocess.run([sys.executable,'-m','team_tools.evaluate_thermoshift',*args],
                          cwd=Path(__file__).resolve().parents[1],
                          capture_output=True,text=True,timeout=15)
    assert result.returncode==code
    assert 'earned_hydraulic' in result.stdout+result.stderr
