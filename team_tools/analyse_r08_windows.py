"""Hash-bound occupied/unoccupied accounting from audited raw CSVs, no rollout."""
import argparse
import csv
from datetime import datetime
import hashlib
import io
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile,BadZipFile
from team_tools import report_r08_results as reporter

class WindowError(ValueError):pass
FIELDS=('agent_reward','total_occupancy','normalized_productivity_regret','normalized_energy_cost',
        'normalized_carbon_emission','electricity_energy_cost','natural_gas_energy_cost','carbon_emitted')
COMPONENTS=('comfort','cost','carbon')
METERS=('electricity_energy_cost','natural_gas_energy_cost','total_energy_cost','total_carbon_emitted')


def require(condition,message):
    if not condition:raise WindowError(message)


def number(value,label):
    try:
        require(not isinstance(value,bool),'boolean '+label)
        result=float(value)
    except (TypeError,ValueError) as exc:raise WindowError('invalid '+label) from exc
    require(math.isfinite(result),'nonfinite '+label)
    return result


def partition_pair(baseline,candidate,weights):
    require(len(weights)==3,'three reward weights required')
    weights=tuple(number(w,'weight') for w in weights)
    require(all(w>=0 for w in weights) and sum(weights)>0,'positive nonnegative reward weights required')
    require(len(baseline)==len(candidate)>0,'paired step count mismatch or empty CSV')
    denominator=sum(weights);parsed=[]
    for source in (baseline,candidate):
        values=[];last=None
        for row in source:
            try:
                stamp=row['timestamp'];require(isinstance(stamp,str),'timestamp string required')
                time=datetime.fromisoformat(stamp)
                if last is not None:require((time-last).total_seconds()==300,'duplicate, unordered or gapped timestamp')
                data={key:number(row[key],key) for key in FIELDS}
            except (KeyError,TypeError,ValueError) as exc:raise WindowError('invalid CSV row: '+str(exc)) from exc
            last=time;require(data['total_occupancy']>=0,'negative occupancy')
            losses=(-weights[0]*data['normalized_productivity_regret']/denominator,
                     weights[1]*data['normalized_energy_cost']/denominator,
                     weights[2]*data['normalized_carbon_emission']/denominator)
            require(math.isclose(math.fsum(losses),-data['agent_reward'],rel_tol=1e-6,abs_tol=1e-8),
                    'per-step weighted components disagree with reward')
            values.append({'timestamp':stamp,'occupied':data['total_occupancy']>0,'occupancy':data['total_occupancy'],
                'losses':losses,'reward':data['agent_reward'],'electricity_energy_cost':data['electricity_energy_cost'],
                'natural_gas_energy_cost':data['natural_gas_energy_cost'],'total_carbon_emitted':data['carbon_emitted']})
        parsed.append(values)
    b,c=parsed;steps=len(b)
    require(all(x['timestamp']==y['timestamp'] and x['occupancy']==y['occupancy'] for x,y in zip(b,c)),
            'paired timestamps or exogenous occupancy do not align')
    result={'steps':steps}
    for label,predicate in [('occupied',lambda r:r['occupied']),('unoccupied',lambda r:not r['occupied']),('total',lambda r:True)]:
        indices=[i for i,row in enumerate(b) if predicate(row)];n=len(indices)
        group={'steps':n}
        for role,arm in [('baseline',b),('candidate',c)]:
            reward=math.fsum(arm[i]['reward'] for i in indices)
            metrics={'reward_sum':reward,'loss_contribution':-reward/steps,
                     'mean_loss_within_window':-reward/n if n else None}
            metrics.update({f'weighted_{component}_loss_contribution':math.fsum(arm[i]['losses'][j] for i in indices)/steps
                            for j,component in enumerate(COMPONENTS)})
            for key in METERS:
                if key!='total_energy_cost':metrics[key]=math.fsum(arm[i][key] for i in indices)
            metrics['total_energy_cost']=metrics['electricity_energy_cost']+metrics['natural_gas_energy_cost']
            group[role]=metrics
        group['delta_loss_contribution']=group['candidate']['loss_contribution']-group['baseline']['loss_contribution']
        group['delta_weighted_loss_contributions']={component:group['candidate'][f'weighted_{component}_loss_contribution']
            -group['baseline'][f'weighted_{component}_loss_contribution'] for component in COMPONENTS}
        result[label]=group
    return result


def member(archive,name,checksum,limit=64*1024*1024):
    info=archive.getinfo(name);require(info.file_size<=limit,'raw member exceeds size limit')
    raw=archive.read(name);require(hashlib.sha256(raw).hexdigest()==checksum,'raw member SHA256 mismatch: '+name)
    return raw


def csv_rows(raw):
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    require(reader.fieldnames is not None and len(reader.fieldnames)==len(set(reader.fieldnames)),'duplicate or empty CSV headers')
    require({'timestamp',*FIELDS}<=set(reader.fieldnames),'missing CSV columns')
    return list(reader)


def analyse(audit,zip_path):
    with Path(zip_path).open('rb') as f:observed=hashlib.file_digest(f,'sha256').hexdigest()
    require(observed==audit['provenance']['results_zip_sha256'],'results ZIP does not match audited SHA256')
    cases=[];prefix=audit['provenance']['experiment_prefix']
    with ZipFile(zip_path) as archive:
        require(len(archive.namelist())==len(set(archive.namelist())),'duplicate ZIP members')
        for index,case in enumerate(audit['cases']):
            arms=[];weights=[]
            for offset,(role,policy) in enumerate([('baseline',reporter.BASELINE),('candidate',reporter.CANDIDATE)]):
                arm_id=f'{prefix}-{2*index+offset+1:03}'
                directory=f'raw/{arm_id}/results/{case["scenario"]}/{policy}'
                hashes=case['arm_artifact_sha256'][role]
                summary=json.loads(member(archive,directory+'/summary.json',hashes['summary_sha256'],8*1024*1024).decode('utf-8'))
                require(summary.get('policy')==policy and summary.get('total_steps')==8640,'raw summary policy/steps mismatch')
                weights.append(tuple(number(summary[key],key) for key in ('productivity_weight','energy_weight','carbon_weight')))
                arms.append(csv_rows(member(archive,directory+'/reward_components.csv',hashes['measured_components_sha256'])))
            require(weights[0]==weights[1],'reward weights differ between policies')
            result=partition_pair(arms[0],arms[1],weights[0]);require(result['steps']==8640,'full window analysis requires8640steps')
            for role in ('baseline','candidate'):
                totals=result['total'][role];expected=case[role]
                require(math.isclose(totals['loss_contribution'],expected['loss'],rel_tol=1e-10,abs_tol=1e-8),
                        'CSV total reward does not reconcile to audited loss')
                for component in COMPONENTS:
                    require(math.isclose(totals[f'weighted_{component}_loss_contribution'],expected[f'weighted_{component}_loss'],rel_tol=1e-10,abs_tol=1e-8),
                            'CSV component does not reconcile to audited loss')
                for key in METERS:
                    require(math.isclose(totals[key],expected['measured'][key],rel_tol=1e-10,abs_tol=1e-6),'CSV meter does not reconcile to audit')
            cases.append({'scenario':case['scenario'],**result})
    return {'schema':'r08-window-analysis-v1','status':'AUDIT_BOUND_ACCOUNTING','cases':cases,
        'input_audit_sha256':audit['input_audit_sha256'],'results_zip_sha256':observed,
        'limitations':['Contributions use the full8640-step denominator; subset means are separate.',
            'Occupied/unoccupied grouping is descriptive, not causal attribution to water reset events.',
            'Empty occupied group is not evidence of occupied comfort. No leaderboard prediction.']}


def export(data,output):
    output=Path(output);require(not output.exists() and not output.is_symlink(),'output directory must be fresh')
    output.mkdir(parents=True,exist_ok=False)
    (output/'R08_WINDOWS.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    rows=[]
    with (output/'windows.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f);writer.writerow(('scenario','window','steps','r04_loss_contribution','r08_loss_contribution','delta',
            'r04_electricity_cost','r08_electricity_cost','r04_gas_cost','r08_gas_cost'))
        for case in data['cases']:
            for label in ('occupied','unoccupied'):
                g=case[label];b,c=g['baseline'],g['candidate']
                writer.writerow((case['scenario'],label,g['steps'],b['loss_contribution'],c['loss_contribution'],g['delta_loss_contribution'],
                    b['electricity_energy_cost'],c['electricity_energy_cost'],b['natural_gas_energy_cost'],c['natural_gas_energy_cost']))
                rows.append((case['scenario'],label,g['steps'],g['delta_loss_contribution']))
    md=['# R08 occupied/unoccupied accounting','',*reporter.common.table(('Case','Window','Steps','Delta full-loss contribution'),rows),'',*data['limitations']]
    (output/'R08_WINDOWS.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    files=sorted(output.iterdir())
    manifest={'schema':'r08-windows-export-v1','input_audit_sha256':data['input_audit_sha256'],'results_zip_sha256':data['results_zip_sha256'],
              'files_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    (output/'export_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--audit',type=Path,required=True);p.add_argument('--results-zip',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args(argv)
    try:export(analyse(reporter.read_audit(args.audit),args.results_zip),args.output)
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,OverflowError,BadZipFile) as exc:
        print('WINDOW_ANALYSIS_REJECTED: '+str(exc),file=sys.stderr);return 1
    print('AUDIT_BOUND_ACCOUNTING | '+str(args.output/'R08_WINDOWS.md'));return 0

if __name__=='__main__':raise SystemExit(main())
