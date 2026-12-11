"""R23 objective checks against scorer primitives and Gaussian integration."""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.integrate import quad
from scipy.stats import norm

from smart_buildings.smart_control.reward.electricity_energy_cost import ElectricityEnergyCost
from smart_buildings.smart_control.reward.natural_gas_energy_cost import NaturalGasEnergyCost
from smart_buildings.smart_control.reward.setpoint_energy_carbon_regret import SetpointEnergyCarbonRegretFunction
from team.research.nmindui_20261209.expected_regret import (
    Team3ExpectedRegretPolicy, gaussian_shortfall, regret_coefficients,
)
from team.research.nmindui_20261209.economic_horizon import Team3EconomicHorizonPolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import build_r04_milestone as builder
from test_nmindui_pressure_trim import _layout


def _curve(t, lo=293., hi=297.):
    d=max(lo-t,t-hi,0.)
    return d/5. if d<=5. else 1.+((d-5.)/5.)**2


@pytest.mark.parametrize('mean,sigma', [(293.,.2),(297.,.2),(288.,.2),(302.,.2),(287.,.7),(303.,.7),(295.,.01),(293.08,.1)])
def test_analytic_expectation_matches_independent_quadrature(mean,sigma):
    # Integrate in standard-normal coordinates, splitting at every curve kink.
    cuts=sorted({-12.,12.,*[(t-mean)/sigma for t in (288.,293.,297.,302.) if -12.<(t-mean)/sigma<12.]})
    numeric=sum(quad(lambda z:_curve(mean+sigma*z)*norm.pdf(z),a,b,epsabs=1e-11)[0] for a,b in zip(cuts,cuts[1:]))
    assert float(gaussian_shortfall(mean,sigma,293.,297.))==pytest.approx(numeric,abs=1e-10)
    if mean==293.:
        # A five-point Gaussian rule would underestimate this edge by16.48%.
        assert float(gaussian_shortfall(mean,sigma,293.,297.))*5.==pytest.approx(sigma/math.sqrt(2.*math.pi),abs=1e-10)


def test_zero_variance_curve_matches_official_productivity():
    reward=SetpointEnergyCarbonRegretFunction(300.,0.,320000.,820000.,5.,ElectricityEnergyCost(),NaturalGasEnergyCost(),.6,.2,.2)
    for t in (260.,287.9,288.,290.,293.,295.,297.,302.,304.):
        productivity=reward._get_zone_productivity_reward(293.,297.,t,300.,1.)
        expected=1.-productivity/25.
        assert float(gaussian_shortfall(t,0.,293.,297.))==pytest.approx(expected,abs=1e-12)


def test_energy_coefficients_match_actual_public_cost_models():
    electricity,gas=ElectricityEnergyCost(),NaturalGasEnergyCost()
    start=pd.Timestamp('2023-01-03 10:00:00');end=start+pd.Timedelta(minutes=5)
    pe=electricity.cost(start,end,1.);ce=electricity.carbon(start,end,1.)
    pg=np.mean([gas.cost(pd.Timestamp(2023,m,3,10),pd.Timestamp(2023,m,3,10,5),1.) for m in range(1,13)])
    cg=gas.carbon(start,end,1.)
    e,g=320000.,820000.
    expected=np.array([.2*pe/(e*pe+g*pg)+.2*ce/(e*ce+g*cg),.2*pg/(e*pe+g*pg)+.2*cg/(e*ce+g*cg)])
    np.testing.assert_allclose(regret_coefficients(10.,1,4),expected,rtol=1e-13)
    np.testing.assert_array_equal(regret_coefficients(11.9999999,1,4),regret_coefficients(12.,1,4))
    assert not np.array_equal(regret_coefficients(11.+55./60.,1,4),regret_coefficients(12.,1,4))


def test_conditional_shares_zero_occupancy_and_original_reference_targets():
    meta,obs,_=_layout([[1,2,3]])
    p=Team3ExpectedRegretPolicy(meta)
    p.peak=6.;p.leaving=True;p.departures[:]=[1,0,0];p.released[1]=True
    low,high,_,_=p._targets(obs,np.full(3,294.),12.,0)
    np.testing.assert_allclose(p.regret_shares,[1./3.,0.,2./3.])
    assert low[0]==p.comfort[0] and high[0]==p.comfort[1]
    assert p.regret_reference_targets[0][0]>low[0]
    assert low[1]<p.comfort[0]
    obs[p.count_col]=0.
    p._targets(obs,np.full(3,294.),12.,0)
    np.testing.assert_array_equal(p.regret_shares,0.)


def test_common_reference_preserves_future_time_normalization():
    meta,obs,_=_layout([[1,2,3]])
    p=Team3ExpectedRegretPolicy(meta)
    p._targets(obs,np.full(3,294.),11.75,0)
    coefficients=p.regret_coeffs.copy();reference=p.regret_gas_reference
    electric,gas=20000.,5000.
    via_common=sum((a*electric+b*gas)/reference for a,b in coefficients)
    normalized=sum(a*electric+b*gas for a,b in coefficients)
    assert via_common*reference==pytest.approx(normalized,rel=1e-14)
    via_wrong=sum((a*electric+b*gas)/b for a,b in coefficients)
    assert abs(via_wrong*reference-normalized)>1e-5


@pytest.mark.parametrize('regret,horizon,parent',[(False,True,Team3EconomicHorizonPolicy),(True,False,Team3FlowPreservingPressurePolicy)])
def test_flag_off_actions_and_online_state_match_parent(regret,horizon,parent):
    meta,obs,_=_layout([[1,2,3],[4,5]])
    a=parent(meta);b=Team3ExpectedRegretPolicy(meta,regret_enabled=regret,horizon_enabled=horizon)
    for _ in range(2):
        a.reset();b.reset()
        for _ in range(16):
            x,y=a.get_action(obs),b.get_action(obs)
            for k in x:np.testing.assert_array_equal(x[k],y[k])
            for k in ('gain','load','mass','noise','k'):np.testing.assert_equal(getattr(a,k),getattr(b,k))


def test_modified_r22_parent_matches_historical_m42_with_active_planning():
    notebook=json.loads(Path('team/submission/experimental/Team3_R22_M42_20261212.ipynb').read_text())
    scope={}
    for c in notebook['cells']:
        if c['cell_type']=='code' and c['id'] not in ('bootstrap','official-server'):
            exec(compile(''.join(c['source']),c['id'],'exec'),scope)
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3EconomicHorizonPolicy(meta),scope['Team3EconomicHorizonPolicy'](meta)
    for _ in range(2):
        for p in (a,b):p.reset();p.gain[:]=.002;p.coupling[:]=10.;p.horizon_active=True
        temp=np.array([293.,295.,295.5]);args=(np.arange(3),temp,np.full(3,293.3),np.full(3,297.),np.array([-100.,0.,0.]),temp.copy(),260.,332.,np.full(3,2.),True)
        for _ in range(3):
            x,y=a._dispatch(*args),b._dispatch(*args)
            for k in x:np.testing.assert_array_equal(x[k],y[k])
            assert a.horizon_selected==b.horizon_selected


def test_r23_embedded_source_matches_active_local_planner(tmp_path):
    m=builder.build(tmp_path/'package',policy='r23');n=json.loads((tmp_path/'package'/m['notebook']).read_text());scope={}
    for c in n['cells']:
        if c['cell_type']=='code' and c['id'] not in ('bootstrap','official-server'):
            exec(compile(''.join(c['source']),c['id'],'exec'),scope)
    meta,obs,_=_layout([[1,2,3]])
    a,b=Team3ExpectedRegretPolicy(meta),scope['Team3ExpectedRegretPolicy'](meta)
    temp=np.array([293.,295.,295.5])
    for p in (a,b):p.gain[:]=.002;p.coupling[:]=10.
    for _ in range(3):
        outputs=[]
        for p in (a,b):
            lo,hi,_,_=p._targets(obs,temp,12.,0)
            outputs.append(p._dispatch(np.arange(3),temp,lo,hi,np.array([-100.,0.,0.]),temp.copy(),260.,332.,np.full(3,2.),True))
        for k in outputs[0]:np.testing.assert_array_equal(outputs[0][k],outputs[1][k])
    assert a.regret_steps==3 and a.horizon_evaluations==3


def test_combined_comfort_objective_matches_per_person_scorer_and_decomposes():
    meta,_,_=_layout([[1,2,3]])
    p=Team3ExpectedRegretPolicy(meta)
    p.noise[:]=0.;p.regret_shares[:]=[.1,.3,.6]
    temperatures=np.array([[292.5,298.,295.]])
    total=0.
    for group in (np.array([0,2]),np.array([1])):
        # Deliberately different target margins: true metadata band governs cost.
        total+=p._comfort_cost(group,temperatures[:,group],np.full(len(group),294.),np.full(len(group),296.),0)[0]
    official=.6*sum(n*_curve(t,*p.comfort) for n,t in zip((1.,3.,6.),temperatures[0]))/10.
    assert total*p.regret_gas_reference==pytest.approx(official,abs=1e-12)
    p.regret_shares.fill(0.)
    assert p._comfort_cost(np.arange(3),temperatures,np.full(3,294.),np.full(3,296.),0)[0]==0.


def test_original_r04_first_proposal_retains_original_safety_targets():
    from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy
    meta,obs,_=_layout([[1,2,3]])
    p=Team3ExpectedRegretPolicy(meta)
    temp=np.array([293.,295.,295.5])
    lo,hi,_,_=p._targets(obs,temp,12.,0)
    args=(np.arange(3),temp,lo,hi,np.array([-100.,0.,0.]),temp.copy(),260.,332.,np.full(3,2.),True)
    original=list(args);original[2],original[3]=p.regret_reference_targets
    first=p._base_plan(*args);reference=Team3HeatBalancePolicy._dispatch(p,*original)
    for key in first:np.testing.assert_array_equal(first[key],reference[key])


def test_invalid_math_inputs_are_rejected():
    for mean,sigma,lo,hi in ((295.,-.1,293.,297.),(float('nan'),.1,293.,297.),(295.,.1,298.,297.),(295.,.1,float('nan'),297.)):
        with pytest.raises(ValueError):gaussian_shortfall(mean,sigma,lo,hi)
    for hour,day,ahus in ((float('nan'),0,4),(24.,0,4),(12.,7,4),(12.,0,0),(12.,0,1.5)):
        with pytest.raises(ValueError):regret_coefficients(hour,day,ahus)


def test_prospective_gate_keeps_original_strict_rule_visible():
    from team_tools.run_nmindui_r23 import _report
    rows=[{'baseline':{'weighted_comfort_loss':.001},'delta_weighted_comfort_loss':4e-5,
           'delta_weighted_cost_loss':-1e-4,'delta_weighted_carbon_loss':-1e-4,
           'candidate':{'diagnostics':{'horizon_selected':1}}},
          {'baseline':{'weighted_comfort_loss':.001},'delta_weighted_comfort_loss':-5e-5,
           'delta_weighted_cost_loss':-1e-4,'delta_weighted_carbon_loss':-1e-4,
           'candidate':{'diagnostics':{'horizon_selected':1}}}]
    def parent(*args):
        return {'gates':{'relative_mean_loss_reduction':True,'per_case_total_loss_regression':True,
                         'per_case_comfort_regression':False,'activation':True,'source_and_input_provenance':True},'rows':rows}
    report=_report(parent,None,None,None,None)
    assert report['original_strict_comfort_rule_passed'] is False
    assert 'per_case_comfort_regression' not in report['gates']
    assert report['gates']['per_case_comfort_bounded_tradeoff'] is True
    assert report['comfort_protocol']['prospective'] is True
    assert report['status']=='ELIGIBLE_FOR_REVIEW'
    rows[0]['delta_weighted_comfort_loss']=6e-5
    assert _report(parent,None,None,None,None)['status']=='KEEP_R04'


def test_auto_mode_uses_expected_objective_for_zero_and_nonuniform_shares():
    meta,obs,_=_layout([[1,2,3]])
    p=Team3ExpectedRegretPolicy(meta)
    temp=np.array([[292.,295.,295.]])
    lo,hi=np.full(3,293.15),np.full(3,297.15)
    controls=np.array([[0.,1.,1.,0.]])
    args=(np.arange(3),temp,temp.copy(),np.zeros(3),lo,hi,260.,332.,np.full(3,2.),np.ones((1,3)),controls,(0.,0.,False))
    p.regret_shares.fill(0.)
    plan=p._stage(*args)
    np.testing.assert_array_equal(plan['run'],0)
    p.regret_shares[:]=[1.,0.,0.]
    plan=p._stage(*args)
    assert plan['run'][0]==1
    p.regret_shares[:]=[0.,.5,.5]
    plan=p._stage(*args)
    assert plan['run'][0]==0


def test_explicit_modes_preserve_both_first_action_candidates_for_horizon_scoring():
    meta,_,_=_layout([[1,2,3]])
    p=Team3ExpectedRegretPolicy(meta)
    p.regret_shares.fill(0.)
    temp=np.full((2,3),295.)
    controls=np.array([[0.,1.,1.,0.,0.],[0.,1.,1.,0.,1.]])
    plan=p._stage(np.arange(3),temp,temp,np.zeros(3),np.full(3,293.15),np.full(3,297.15),
                  260.,332.,np.full(3,2.),np.ones((2,3)),controls,(0.,0.,False))
    np.testing.assert_array_equal(plan['run'],[0,1])
    assert p._energy(plan,np.full(2,295.),260.,332.,(0.,0.,False))[1]>0.
