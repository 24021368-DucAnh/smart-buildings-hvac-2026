"""Read-only reconciliation and progression decision for R10 pilot, not full audit."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

from team_tools.run_r06_shadow import ROOT,CASES,digest,write_json
from team_tools.run_r10_pilot import POLICIES
from team_tools.analyse_r07_windows import csv_rows,partition_pair
from team_tools.run_nmindui_r10 import valid_prestart

def require(condition,message):
    if not condition:raise ValueError(message)

def reconcile_child_receipt(arm,receipt):
    for key in ('status','failure','steps','diagnostics','guarded_action_steps','wall_s','process_cpu_s'):
        require(key in arm and key in receipt and arm[key]==receipt[key],'child receipt differs:'+key)
    require(type(receipt['guarded_action_steps']) is int and receipt['guarded_action_steps']==0,'guarded child action')

def reconcile_summary(summary,rows,policy,steps):
    require(summary.get('policy')==policy,'summary policy mismatch')
    require(type(summary.get('total_steps')) is int and summary['total_steps']==steps==len(rows),'summary steps mismatch')
    fields={'total_reward':'agent_reward','total_normalized_productivity_regret':'normalized_productivity_regret',
        'total_normalized_energy_cost':'normalized_energy_cost','total_normalized_carbon_emission':'normalized_carbon_emission'}
    for target,source in fields.items():
        expected=math.fsum(float(r[source]) for r in rows);actual=float(summary[target])
        require(math.isfinite(actual) and math.isclose(actual,expected,rel_tol=1e-8,abs_tol=1e-6),target+' mismatch')
    actual=float(summary['avg_reward']);expected=math.fsum(float(r['agent_reward']) for r in rows)/steps
    require(math.isfinite(actual) and math.isclose(actual,expected,rel_tol=1e-8,abs_tol=1e-8),'average reward mismatch')

def verify(pilot):
    pilot=Path(pilot).resolve();raw=json.loads((pilot/'pilot-summary.json').read_text())
    require(raw['status']=='PILOT_COMPLETE' and raw['scope']=='PILOT_ONLY_NOT_FULL_SUITE','complete pilot required')
    require(tuple(raw['policies'])==POLICIES and raw['scenario'] in CASES.values(),'wrong policies/scenario')
    n=raw['steps_per_arm'];require(n in (288,2016) and len(raw['arms'])==2,'wrong pilot size')
    pin=json.loads((pilot/'source-input-pins.json').read_text())
    for key,checksum in pin['source'].items():
        path=(ROOT/key).resolve();require(path.is_relative_to(ROOT),'source path escape')
        require(hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==checksum,'source pin mismatch:'+key)
    for kind,base in (('inputs',ROOT),('staged',pilot)):
        for key,checksum in pin[kind].items():
            path=(base/key).resolve();require(path.is_relative_to(base),'input path escape')
            require(digest(path)==checksum,'input pin mismatch:'+key)
    accounting_path='team_tools/analyse_r07_windows.py'
    committed=subprocess.check_output(['git','show',raw['source_sha']+':'+accounting_path],cwd=ROOT).replace(b'\r\n',b'\n')
    require(committed==(ROOT/accounting_path).read_bytes().replace(b'\r\n',b'\n'),'accounting source differs from pilot commit')
    require(hashlib.sha256(committed).hexdigest()==pin['source'].get(accounting_path),'missing run-start accounting pin')
    parsed=[];weights=[];arms=[]
    for role,policy,arm in zip(('baseline','candidate'),POLICIES,raw['arms']):
        require(arm['policy']==policy and arm['status']=='PILOT_ARM_COMPLETE' and arm['guarded_action_steps']==0,'invalid arm receipt')
        folder=pilot/policy;result=folder/'results'/raw['scenario']/policy
        for path,key in ((result/'summary.json','summary_sha256'),(result/'reward_components.csv','reward_csv_sha256'),
                         (folder/'child-receipt.json','receipt_sha256')):
            require(digest(path)==arm[key],'arm artifact mismatch:'+key)
        reconcile_child_receipt(arm,json.loads((folder/'child-receipt.json').read_text()))
        summary=json.loads((result/'summary.json').read_text());rows=csv_rows((result/'reward_components.csv').read_bytes())
        reconcile_summary(summary,rows,policy,n)
        weights.append(tuple(float(summary[k]) for k in ('productivity_weight','energy_weight','carbon_weight')))
        parsed.append(rows);arms.append({'role':role,'policy':policy,
            **{k:arm[k] for k in ('summary_sha256','reward_csv_sha256','receipt_sha256','wall_s','process_cpu_s')},
            'diagnostics':arm['diagnostics']})
    require(weights[0]==weights[1],'paired weights differ')
    accounting=partition_pair(*parsed,weights[0]);require(accounting==raw['accounting'],'recomputed accounting differs')
    d=arms[1]['diagnostics'];require(valid_prestart(d,n),'invalid candidate diagnostics')
    total=accounting['total'];b,c=total['baseline'],total['candidate']
    require(b['loss_contribution']>0,'nonpositive baseline loss')
    gain=(b['loss_contribution']-c['loss_contribution'])/b['loss_contribution']
    gates={'relative_gain_at_least_0p1pct':gain>=.001,'total_loss_regression':total['delta_loss_contribution']<=1e-7,
           'comfort_regression':total['delta_weighted_loss_contributions']['comfort']<=1e-6,
           'target_activation':d['r10_changed_steps']>0}
    return {'schema':'r10-pilot-reconciliation-v1','status':'INTEGRITY_VERIFIED_PILOT_ONLY','source_sha':raw['source_sha'],
        'scenario':raw['scenario'],'steps_per_arm':n,'accounting':accounting,'relative_loss_reduction':gain,
        'arms':arms,'pilot_gates':gates,'decision':'PROMISING_PILOT_NEEDS_FULL' if all(gates.values()) else 'STOP_R10_PILOT_REGRESSION_OR_NO_GAIN',
        'pilot_summary_sha256':digest(pilot/'pilot-summary.json'),'source_input_manifest_sha256':digest(pilot/'source-input-pins.json'),
        'postrun_accounting_source_sha256':hashlib.sha256(committed).hexdigest(),
        'postrun_sources_sha256_lf':{p:hashlib.sha256((ROOT/p).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
            for p in ('team_tools/audit_r10_pilot.py',accounting_path,'team_tools/run_nmindui_r10.py')},
        'limits':['Accounting source pinned from run start and independently recomputed against original summaries/CSV.',
            'One short development case; not a full5case result or a Kaggle score/promotion.',
            'Activation counts target changes, not a count of changed actuator actions.',
            'Target identity applies to scheduled comfort mode at equal state, not every positive-occupancy observation.']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pilot-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    try:result=verify(a.pilot_dir)
    except Exception as exc:
        write_json(a.output/'audit.json',{'status':'REJECTED','failure':f'{type(exc).__name__}: {exc}'});raise
    write_json(a.output/'audit.json',result);print(result['decision']+' | '+str(a.output/'audit.json'))

if __name__=='__main__':main()
