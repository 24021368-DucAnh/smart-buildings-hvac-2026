"""Recompute descriptive sensitivity from existing verified exports only.
No simulator, model fitting, tests, new rollout or hidden evaluation.
"""
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parents[2]
INPUTS = {
    'R04_vs_R01': 'team/research/nmindui_20261209/R04_VERIFIED_RESULTS.json',
    'R05_vs_R04': 'team/research/nmindui_20261209/r05_verified_20261210/R05_RESULTS.json',
}


def calculate():
    result = {'kind':'DESCRIPTIVE_REANALYSIS_EXISTING_EXPORTS', 'new_rollouts':0,
              'causal_claim':False, 'statistical_significance_test':False, 'trials':{}}
    for label,name in INPUTS.items():
        raw=(ROOT/name).read_bytes();data=json.loads(raw)
        assert data['status']=='VERIFIED'
        rows=data['cases'];assert len(rows)==5
        assert tuple(r['scenario'] for r in rows)==(
            'building_train_1/fairbanks_1','building_train_2/denver_8',
            'building_train_4/phoenix_8','building_train_5/atlanta_6','building_train_7/singapore_6')
        baseline=[r['baseline']['loss'] for r in rows]
        candidate=[r['candidate']['loss'] for r in rows]
        gains=[b-c for b,c in zip(baseline,candidate)]
        for r,b,c in zip(rows,baseline,candidate):
            assert math.isclose(r['delta_loss'], c-b,rel_tol=1e-10,abs_tol=1e-15)
        bmean=sum(baseline)/5;cmean=sum(candidate)/5
        recorded=data['mean']['loss']
        policies=(('team3_heat_balance_r01','team3_flow_pressure_r04') if label=='R04_vs_R01'
                  else ('team3_flow_pressure_r04','team3_post_trim_rank_r05'))
        assert set(recorded)==set(policies)
        assert math.isclose(recorded[policies[0]],bmean,rel_tol=1e-12)
        assert math.isclose(recorded[policies[1]],cmean,rel_tol=1e-12)
        trial={'input':name,'input_sha256':hashlib.sha256(raw).hexdigest(),
               'baseline_mean':bmean,'candidate_mean':cmean,
               'relative_mean_loss_reduction_percent':100*(bmean-cmean)/bmean,
               'scenario_count':5,'steps_per_arm':8640,
               'first_case_baseline_loss_share':baseline[0]/sum(baseline),
               'first_case_signed_share_of_total_gain':gains[0]/sum(gains) if sum(gains) else None,
               'leave_one_case_out':[]}
        for i,r in enumerate(rows):
            b=(sum(baseline)-baseline[i])/4;c=(sum(candidate)-candidate[i])/4
            trial['leave_one_case_out'].append({'omitted_scenario':r['scenario'],
                'baseline_mean_remaining4':b,'candidate_mean_remaining4':c,
                'relative_mean_loss_reduction_percent_remaining4':100*(b-c)/b,
                'scope':'Post-hoc descriptive sensitivity, not a new held-out test or replacement acceptance gate.'})
        result['trials'][label]=trial
    coef=4180*1000*.108/3600
    result['synthetic_plant_only_example']={
        'coil_W':12000,'water_K':330,'supply_K':[290,300],'COIL_WK':coef,
        'pump_pressure_before_clipping':[(12000/(coef*(330-s)))**2*1.03 for s in (290,300)],
        'boost_threshold':9,
        'scope':'Hypothetical inputs to inherited plant composition only; reachable simultaneous dispatch rows and component-guard feasibility NOT ESTABLISHED. Not an observed R05/R06 failure.'}
    return result


if __name__=='__main__':
    output=ROOT/'team/report/R06_DIRECTION_EVIDENCE.json'
    output.write_text(json.dumps(calculate(),indent=2)+'\n',encoding='utf-8')
    print(output.name)
