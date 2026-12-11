import json
import numpy as np
import pandas as pd
import pytest
from team_tools.directional_buffer_pilot import ARMS, STEPS, accounting, gate


def metrics(d=.998,h=.9999,dc=0.,hc=0.):
    return {'r04':{'loss':1.,'weighted_comfort':.1},'symmetric_half':{'loss':h,'weighted_comfort':.1+hc},'directional':{'loss':d,'weighted_comfort':.1+dc}}


def test_gate_rejects_gain_due_only_to_shrinkage_or_comfort_regression():
    activation={f'directional_vs_{a}_{k}_steps':1 for a in ('r04','half') for k in ('target','action')}
    assert gate(metrics(),activation)['decision']=='PASS_FAIRBANKS_ONLY'
    assert gate(metrics(h=.997),activation)['decision']=='STOP_NO_PROMOTION'
    assert gate(metrics(dc=1.01e-6),activation)['decision']=='STOP_NO_PROMOTION'
    assert gate(metrics(d=.9995),activation)['decision']=='STOP_NO_PROMOTION'
    assert gate(metrics(),{**activation,'directional_vs_half_action_steps':0})['decision']=='STOP_NO_PROMOTION'
    assert gate(metrics(h=.997,hc=2e-6),activation)['decision']=='PASS_FAIRBANKS_ONLY'


def test_accounting_reconciles_weighted_loss_and_rejects_corrupt_rows(tmp_path):
    path=tmp_path/'reward_components.csv'
    frame=pd.DataFrame(dict(timestamp=pd.date_range('2023-01-01',periods=STEPS,freq='5min'),agent_reward=np.full(STEPS,-.56),
        normalized_productivity_regret=np.full(STEPS,-.2),normalized_energy_cost=np.full(STEPS,.7),
        normalized_carbon_emission=np.full(STEPS,1.5),total_occupancy=np.ones(STEPS)))
    summary=dict(productivity_weight=.6,energy_weight=.2,carbon_weight=.2,total_steps=STEPS,total_reward=-.56*STEPS)
    frame.to_csv(path,index=False);m,_=accounting(path,summary)
    assert m.pop('weights')==[.6,.2,.2]
    assert m==pytest.approx(dict(loss=.56,weighted_comfort=.12,weighted_cost=.14,weighted_carbon=.30))
    frame.loc[5,'agent_reward']=0.;frame.to_csv(path,index=False)
    with pytest.raises(ValueError,match='decomposition'):accounting(path,summary)
    frame.loc[5,'agent_reward']=np.nan;frame.to_csv(path,index=False)
    with pytest.raises(ValueError,match='nonfinite'):accounting(path,summary)


def test_nonfinite_summary_total_is_rejected(tmp_path):
    path=tmp_path/'r.csv'
    pd.DataFrame(dict(timestamp=pd.date_range('2023-01-01',periods=STEPS,freq='5min'),agent_reward=np.zeros(STEPS),normalized_productivity_regret=np.zeros(STEPS),normalized_energy_cost=np.zeros(STEPS),normalized_carbon_emission=np.zeros(STEPS),total_occupancy=np.zeros(STEPS))).to_csv(path,index=False)
    s=dict(productivity_weight=.6,energy_weight=.2,carbon_weight=.2,total_steps=STEPS,total_reward=float('nan'))
    with pytest.raises(ValueError,match='summary'):accounting(path,s)


def test_paired_objective_weights_must_be_identical():
    from team_tools.directional_buffer_pilot import common_objective
    m={a:{'weights':[.6,.2,.2]} for a in ARMS}
    common_objective(m)
    m['directional']['weights']=[.5,.25,.25]
    with pytest.raises(ValueError,match='weights'):common_objective(m)


def test_actual_proto_float32_roundoff_is_accepted_without_relaxing_performance_gates(tmp_path):
    # Independently rounded protobuf fields from the completed baseline;
    # their exact real-valued identity differs at1.19e-8, without data corruption.
    path=tmp_path/'r.csv'
    frame=pd.DataFrame(dict(timestamp=pd.date_range('2023-01-01',periods=STEPS,freq='5min'),agent_reward=np.full(STEPS,-.1700149476528167),
        normalized_productivity_regret=np.zeros(STEPS),normalized_energy_cost=np.full(STEPS,.2481878697872162),
        normalized_carbon_emission=np.full(STEPS,.6018869280815125),total_occupancy=np.zeros(STEPS)))
    frame.to_csv(path,index=False)
    s=dict(productivity_weight=.6,energy_weight=.2,carbon_weight=.2,total_steps=STEPS,total_reward=-.1700149476528167*STEPS)
    result,_=accounting(path,s)
    assert result['loss']==pytest.approx(.1700149476528167)
    frame.loc[5,'agent_reward']+=1e-5;frame.to_csv(path,index=False)
    with pytest.raises(ValueError,match='decomposition'):accounting(path,s)
