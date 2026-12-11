"""Synthetic metadata faults, never control-performance evidence."""
from copy import deepcopy
import math
import pytest
from team_tools import analyse_r15_ablation as tool


def reports():
    result={}
    for index,(name,policy) in enumerate(tool.POLICIES.items(),1):
        rows=[];artifacts=[]
        for i,scenario in enumerate(tool.CASES):
            base=.02;candidate=base+index*(i-3)*1e-6
            components={'comfort':.001,'cost':.009,'carbon':.01}
            b={'loss':base,**{'weighted_'+k+'_loss':v for k,v in components.items()}}
            c={**b,'loss':candidate,'weighted_cost_loss':components['cost']+candidate-base,
               'diagnostics':{'pulse_selected_plans':i,'empty_early_confirm_steps':i,
                              'empty_recovery_preheat_steps':0}}
            rows.append({'scenario':scenario,'baseline':b,'candidate':c,'delta_loss':candidate-base,
                         **{'delta_weighted_'+k+'_loss':c['weighted_'+k+'_loss']-b['weighted_'+k+'_loss']
                            for k in components}})
            for p in (tool.BASELINE,policy):
                artifacts.append({'scenario':scenario,'policy':p,
                    'measured_components_sha256':str(i+1)*64 if p==tool.BASELINE else str(index+5)*64})
        mb=math.fsum(x['baseline']['loss'] for x in rows)/5
        mc=math.fsum(x['candidate']['loss'] for x in rows)/5
        result[name]={'status':'VERIFIED_FULL','steps_per_arm':8640,'arm_count':10,
            'rows':rows,'mean_loss':{tool.BASELINE:mb,policy:mc},
            'relative_loss_reduction':(mb-mc)/mb,'verified_artifacts':artifacts}
    return result


def test_combination_reports_signed_components_and_interaction():
    data=tool.analyse(reports())
    first=data['cases'][0]
    assert first['delta_r15_minus_r13']['loss']==pytest.approx(-6e-6)
    assert first['interaction']['loss']==pytest.approx(0.,abs=1e-16)
    assert first['delta_r15_minus_r13']['cost']==pytest.approx(-6e-6)
    budget=data['regression_removal_counterfactual']
    assert budget['mean_loss_removed']==pytest.approx(6e-7)
    assert budget['extra_relative_gain']==pytest.approx(3e-5)
    r=reports();r['R15']['rows'][0]['candidate']['loss']-=1e-6
    # Fixture should be rejected until all metadata is consistently changed.
    with pytest.raises(ValueError):tool.analyse(r)


@pytest.mark.parametrize('fault',['missing_case','duplicate_case','missing_artifact',
                                'duplicate_artifact','baseline_hash','mean','delta','nonfinite',
                                'bad_hash','smoke','steps','counter'])
def test_incompatible_or_internally_inconsistent_reports_are_rejected(fault):
    r=reports();d=r['R15']
    if fault=='missing_case':d['rows'].pop()
    elif fault=='duplicate_case':d['rows'][-1]['scenario']=d['rows'][0]['scenario']
    elif fault=='missing_artifact':d['verified_artifacts'].pop()
    elif fault=='duplicate_artifact':d['verified_artifacts'][-1]=deepcopy(d['verified_artifacts'][0])
    elif fault=='baseline_hash':d['verified_artifacts'][0]['measured_components_sha256']='f'*64
    elif fault=='mean':d['mean_loss'][tool.POLICIES['R15']]+=.001
    elif fault=='delta':d['rows'][0]['delta_loss']=.123
    elif fault=='nonfinite':d['rows'][0]['candidate']['weighted_cost_loss']=float('nan')
    elif fault=='bad_hash':d['verified_artifacts'][0]['measured_components_sha256']='z'*64
    elif fault=='smoke':d['status']='SUCCEEDED_SMOKE'
    elif fault=='steps':d['steps_per_arm']=288
    elif fault=='counter':d['rows'][0]['candidate']['diagnostics']['pulse_selected_plans']=True
    with pytest.raises(ValueError):tool.analyse(r)


def test_source_component_composition_must_preserve_the_declared_parents():
    mapping=source_fixture()
    tool.verify_components(mapping)
    key=tool.COMPONENT_FILES['R15'][0];mapping['R15'][key]=b'changed\n'
    with pytest.raises(ValueError,match='component'):tool.verify_components(mapping)


def source_fixture():
    mapping={name:{p:b'same\n' for p in (*paths,*tool.COMMON_FILES,'pressure_trim.py')}
             for name,paths in tool.COMPONENT_FILES.items()}
    old=b'class Team3FlowPreservingPressurePolicy:\n def _dispatch(self,max_flow):\n  plan=super()._dispatch(max_flow)\n  return plan\n'
    new=b'class Team3FlowPreservingPressurePolicy:\n def _dispatch(self,max_flow):\n  plan=super()._dispatch(max_flow)\n  return self._trim_selected_plan(plan,max_flow)\n def _trim_selected_plan(self,plan,max_flow):\n  """Extraction."""\n  return plan\n'
    for name in mapping:mapping[name]['pressure_trim.py']=old if name=='R13' else new
    mapping['R15']['recovered_pulse.py']=(b'from .empty_recovery import Team3EmptyRecoveryPolicy\n'
        b'from .two_step_pulse import Team3TwoStepPulsePolicy\n'
        b'class Team3RecoveredPulsePolicy(Team3TwoStepPulsePolicy,Team3EmptyRecoveryPolicy): pass\n')
    return mapping


def test_source_refactor_is_disclosed_but_changed_arithmetic_or_mro_is_rejected():
    mapping=source_fixture();binding=tool.verify_components(mapping)
    assert binding['pressure_trim_bytes_identical'] is False
    assert binding['pressure_trim_normalized_ast_identical'] is True
    bad=deepcopy(mapping);bad['R15']['pressure_trim.py']=bad['R15']['pressure_trim.py'].replace(b'return plan\n',b'return 123\n')
    with pytest.raises(ValueError):tool.verify_components(bad)
    bad=deepcopy(mapping);bad['R15']['recovered_pulse.py']=bad['R15']['recovered_pulse.py'].replace(
        b'(Team3TwoStepPulsePolicy,Team3EmptyRecoveryPolicy)',b'(Team3EmptyRecoveryPolicy,Team3TwoStepPulsePolicy)')
    with pytest.raises(ValueError):tool.verify_components(bad)


def test_reported_paired_baseline_metrics_cannot_disagree_with_same_csv_identity():
    r=reports();d=r['R15'];row=d['rows'][0]
    row['baseline']['loss']+=1e-6;row['baseline']['weighted_cost_loss']+=1e-6
    row['delta_loss']-=1e-6;row['delta_weighted_cost_loss']-=1e-6
    mb=math.fsum(x['baseline']['loss'] for x in d['rows'])/5
    d['mean_loss'][tool.BASELINE]=mb
    d['relative_loss_reduction']=(mb-d['mean_loss'][tool.POLICIES['R15']])/mb
    with pytest.raises(ValueError,match='paired baseline'):tool.analyse(r)


def test_valid_nonadditive_reports_keep_the_interaction_residual():
    r=reports();d=r['R15'];row=d['rows'][0]
    row['candidate']['loss']-=1e-6;row['candidate']['weighted_cost_loss']-=1e-6
    row['delta_loss']-=1e-6;row['delta_weighted_cost_loss']-=1e-6
    mb=d['mean_loss'][tool.BASELINE]
    mc=math.fsum(x['candidate']['loss'] for x in d['rows'])/5
    d['mean_loss'][tool.POLICIES['R15']]=mc;d['relative_loss_reduction']=(mb-mc)/mb
    case=tool.analyse(r)['cases'][0]
    assert case['interaction']['loss']==pytest.approx(-1e-6)
    assert case['delta_r15_minus_r13']['loss']==pytest.approx(-7e-6)


def test_identical_reported_candidate_csv_cannot_have_different_reward_totals():
    r=reports()
    source=next(a for a in r['R13']['verified_artifacts'] if a['policy']==tool.POLICIES['R13'])
    target=next(a for a in r['R15']['verified_artifacts'] if a['policy']==tool.POLICIES['R15'])
    target['measured_components_sha256']=source['measured_components_sha256']
    with pytest.raises(ValueError,match='identical candidate CSV'):
        tool.analyse(r)
