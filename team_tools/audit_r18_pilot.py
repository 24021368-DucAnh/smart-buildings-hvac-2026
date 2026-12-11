"""Read-only reconciliation and progression decision for R18 pilot, not full audit."""
import argparse
import ast
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
from zipfile import ZipFile

from team_tools.run_r06_shadow import ROOT,CASES,digest,write_json
from team_tools.run_r18_pilot import POLICIES
from team_tools.analyse_r07_windows import csv_rows,partition_pair
from team_tools.run_nmindui_r18 import valid_rearm

def require(condition,message):
    if not condition:raise ValueError(message)

BASE_SOURCE=('team_tools/r06_shadow.py','team_tools/run_r06_shadow.py','team_tools/run_batch.py',
    'team_tools/dataset.py','pyproject.toml','uv.lock',
    'team/research/nmindui_20261209/R06_WITNESS_POLICY_PINS.json')
POSTRUN_ONLY={'team_tools/audit_r18_pilot.py','tests/test_r18_occupancy_rearm.py'}

def validate_source_sha(observed,expected):
    require(isinstance(expected,str) and re.fullmatch('[0-9a-f]{40}',expected)
            and observed==expected,'expected source SHA differs from pilot')

def source_archive(sha):
    data=subprocess.check_output(['git','-c','core.autocrlf=false','archive','--format=zip',sha],cwd=ROOT)
    with ZipFile(io.BytesIO(data)) as z:return {n:z.read(n) for n in z.namelist() if not n.endswith('/')}

def verify_source_inventory(pins,files,root):
    root=Path(root).resolve()
    expected={p for p in files if p.endswith('.py') and (
        (p.startswith('smart_buildings/') and not {'results','__pycache__'} & set(p.split('/')))
        or p.startswith('team/policy/')
        or (p.startswith('team_tools/') and not {'results','__pycache__'} & set(p.split('/')))
        or (p.startswith('team/research/nmindui_20261209/') and p.count('/')==3))}
    tree=ast.parse(files['team_tools/run_r18_pilot.py'])
    extra=[ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='EXTRA' for t in n.targets)]
    require(len(extra)==1 and isinstance(extra[0],tuple),'commit EXTRA inventory missing')
    expected.update(BASE_SOURCE);expected.update(extra[0])
    require(set(pins)==expected,'source inventory differs from committed complete set')
    for key in expected:
        require(key in files,'source absent from commit:'+key)
        require(hashlib.sha256(files[key].replace(b'\r\n',b'\n')).hexdigest()==pins[key],
                'source pin differs from expected commit:'+key)
        if key not in POSTRUN_ONLY:
            path=(root/key).resolve();require(path.is_relative_to(root),'source path escape')
            require(hashlib.sha256(path.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==pins[key],
                    'current numerical source differs:'+key)

def normalized_inventory(values):
    result={}
    for key,value in values.items():
        name=key.replace('\\','/')
        require(name not in result and not name.startswith('/') and ':' not in name
                and not {'..','.'} & set(name.split('/')),'ambiguous inventory path')
        result[name]=value
    return result

def verify_input_inventory(pin,root,pilot,scenario):
    root,pilot=Path(root).resolve(),Path(pilot).resolve()
    source=root/'smart_buildings/training_scenarios'/scenario;dest=pilot/'staged'/scenario
    names=('config.gin','config.yaml','floor_plan.npy','zone_map.npy')
    expected={p:(source/p) for p in names};inputs={p.relative_to(root).as_posix():digest(p) for p in expected.values()}
    text=(source/'config.gin').read_text(encoding='utf-8')
    for field,target in (('weather_csv_path','weather.csv'),('floor_plan_filepath','floor_plan.npy'),('zone_map_filepath','zone_map.npy')):
        pattern=rf'(?m)^(\s*{field}\s*=\s*)([\x22\x27].*[\x22\x27])\s*(?:#.*)?$'
        matches=list(re.finditer(pattern,text));require(len(matches)==1,'expected one original macro:'+field)
        path=(root/ast.literal_eval(matches[0][2].replace('\\','/'))).resolve()
        require(path.is_relative_to(root),'original input escape')
        inputs[path.relative_to(root).as_posix()]=digest(path);expected[target]=path
        text=re.sub(pattern,lambda m:m[1]+json.dumps((dest/target).as_posix()),text)
    text=re.sub(r'(?m)^(\s*metrics_path\s*=).*$',lambda m:m[1]+' '+json.dumps((dest/'metrics').as_posix()),text)
    observed_inputs=normalized_inventory(pin['inputs']);staged=normalized_inventory(pin['staged'])
    require(observed_inputs==inputs,'original input inventory/digest mismatch')
    require(set(staged)=={(dest/p).relative_to(pilot).as_posix() for p in expected},'staged input inventory mismatch')
    for name,original in expected.items():
        actual=dest/name;require(digest(actual)==staged[actual.relative_to(pilot).as_posix()],'staged pin mismatch')
        if name=='config.gin':require(actual.read_text(encoding='utf-8')==text,'staged GIN rewrite differs')
        else:require(actual.read_bytes()==original.read_bytes(),'staged copy differs from original:'+name)

def reconcile_child_receipt(arm,receipt,expected_steps=None):
    for key in ('status','failure','steps','diagnostics','guarded_action_steps','wall_s','process_cpu_s'):
        require(key in arm and key in receipt and arm[key]==receipt[key],'child receipt differs:'+key)
    require(type(receipt['guarded_action_steps']) is int and receipt['guarded_action_steps']==0,'guarded child action')
    require(receipt['failure'] is None and receipt['status']=='PILOT_ARM_COMPLETE','unsuccessful child receipt')
    if expected_steps is not None:require(type(receipt['steps']) is int and receipt['steps']==expected_steps,'child steps mismatch')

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

def required_pilot_gates(scenario):
    # Predeclared Atlanta is a regression-only screen, not a second gain/activation screen.
    return (('total_loss_regression','comfort_regression') if scenario==CASES['atlanta'] else
            ('relative_gain_at_least_0p1pct','total_loss_regression','comfort_regression','target_activation'))


def pilot_decision(gates,scenario,steps=2016):
    if steps!=2016:return 'PREFLIGHT_ONLY'
    return ('PROMISING_PILOT_NEEDS_FULL' if all(gates[k] for k in required_pilot_gates(scenario))
            else 'STOP_R18_PILOT_REGRESSION_OR_NO_GAIN')


def verify(pilot,expected_source_sha):
    pilot=Path(pilot).resolve();raw=json.loads((pilot/'pilot-summary.json').read_text())
    require(raw['status']=='PILOT_COMPLETE' and raw['scope']=='PILOT_ONLY_NOT_FULL_SUITE','complete pilot required')
    require(tuple(raw['policies'])==POLICIES and raw['scenario'] in CASES.values(),'wrong policies/scenario')
    n=raw['steps_per_arm'];require(type(n) is int and n in (288,2016) and len(raw['arms'])==2,'wrong pilot size')
    validate_source_sha(raw['source_sha'],expected_source_sha)
    pin=json.loads((pilot/'source-input-pins.json').read_text())
    files=source_archive(expected_source_sha)
    verify_source_inventory(pin['source'],files,ROOT)
    verify_input_inventory(pin,ROOT,pilot,raw['scenario'])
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
        reconcile_child_receipt(arm,json.loads((folder/'child-receipt.json').read_text()),n)
        summary=json.loads((result/'summary.json').read_text());rows=csv_rows((result/'reward_components.csv').read_bytes())
        reconcile_summary(summary,rows,policy,n)
        weights.append(tuple(float(summary[k]) for k in ('productivity_weight','energy_weight','carbon_weight')))
        parsed.append(rows);arms.append({'role':role,'policy':policy,
            **{k:arm[k] for k in ('summary_sha256','reward_csv_sha256','receipt_sha256','wall_s','process_cpu_s')},
            'diagnostics':arm['diagnostics']})
    require(weights[0]==weights[1],'paired weights differ')
    accounting=partition_pair(*parsed,weights[0]);require(accounting==raw['accounting'],'recomputed accounting differs')
    d=arms[1]['diagnostics'];require(valid_rearm(d,n),'invalid candidate diagnostics')
    total=accounting['total'];b,c=total['baseline'],total['candidate']
    require(b['loss_contribution']>0,'nonpositive baseline loss')
    gain=(b['loss_contribution']-c['loss_contribution'])/b['loss_contribution']
    gates={'relative_gain_at_least_0p1pct':gain>=.001,'total_loss_regression':total['delta_loss_contribution']<=1e-7,
           'comfort_regression':total['delta_weighted_loss_contributions']['comfort']<=1e-6,
           'target_activation':d['r18_released_zone_steps']>0}
    return {'schema':'r18-pilot-reconciliation-v1','status':'INTEGRITY_VERIFIED_PILOT_ONLY','source_sha':raw['source_sha'],
        'scenario':raw['scenario'],'steps_per_arm':n,'accounting':accounting,'relative_loss_reduction':gain,
        'arms':arms,'pilot_gates':gates,'required_pilot_gates':required_pilot_gates(raw['scenario']),
        'decision':pilot_decision(gates,raw['scenario'],n),
        'pilot_summary_sha256':digest(pilot/'pilot-summary.json'),'source_input_manifest_sha256':digest(pilot/'source-input-pins.json'),
        'postrun_accounting_source_sha256':hashlib.sha256(committed).hexdigest(),
        'inventory_verification':{'expected_source_sha':expected_source_sha,'source_files':len(pin['source']),
            'original_inputs':len(pin['inputs']),'staged_inputs':len(pin['staged']),
            'current_file_exemptions':sorted(POSTRUN_ONLY),
            'exemption_reason':'Postrun auditor and strengthened tests may differ; their run-start pins still match the complete expected Git commit. Numerical code must match.'},
        'postrun_sources_sha256_lf':{p:hashlib.sha256((ROOT/p).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
            for p in ('team_tools/audit_r18_pilot.py',accounting_path,'team_tools/run_nmindui_r18.py')},
        'limits':['Accounting source pinned from run start and independently recomputed against original summaries/CSV.',
            'One short development case; not a full5case result or a Kaggle score/promotion.',
            'Activation counts released target zone-steps after rearming, not a count of changed final actuator actions.',
            'Source/input consistency checks and child receipts are not cryptographic execution attestation.',
            'Clearing the ledger is conservative about returns; unchanged departure classification can still be wrong.']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pilot-dir',type=Path,required=True)
    p.add_argument('--expected-source-sha',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    try:result=verify(a.pilot_dir,a.expected_source_sha)
    except Exception as exc:
        write_json(a.output/'audit.json',{'status':'REJECTED','failure':f'{type(exc).__name__}: {exc}'});raise
    write_json(a.output/'audit.json',result);print(result['decision']+' | '+str(a.output/'audit.json'))

if __name__=='__main__':main()
