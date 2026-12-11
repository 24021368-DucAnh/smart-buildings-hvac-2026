import pytest
from team_tools.audit_r09_pilot import reconcile_summary

def fixture():
    rows=[dict(agent_reward=-.2,normalized_productivity_regret=-.1,
               normalized_energy_cost=.2,normalized_carbon_emission=.3)]*2
    summary=dict(policy='r09',total_steps=2,total_reward=-.4,avg_reward=-.2,
        total_normalized_productivity_regret=-.2,total_normalized_energy_cost=.4,
        total_normalized_carbon_emission=.6)
    return summary,rows

def test_summary_reconciles_independent_reward_and_component_totals():
    s,r=fixture();reconcile_summary(s,r,'r09',2)

@pytest.mark.parametrize('key,value',[('policy','r04'),('total_steps',3),('total_reward',-.3),
    ('avg_reward',float('nan')),('total_normalized_productivity_regret',-.3),
    ('total_normalized_energy_cost',.5),('total_normalized_carbon_emission',.7)])
def test_summary_mismatch_rejected(key,value):
    s,r=fixture();s[key]=value
    with pytest.raises(ValueError):reconcile_summary(s,r,'r09',2)
