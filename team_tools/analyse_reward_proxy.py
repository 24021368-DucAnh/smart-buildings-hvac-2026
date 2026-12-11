"""Offline reward/proxy accounting from VERIFIED R04 exports; no policy rollout.

Original GIN is read only to interpret frozen training evidence, never inference.
Default tariff classes are the competition source model, not current real rates.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys
from zipfile import ZipFile, BadZipFile
import pandas as pd
from smart_buildings.smart_control.reward.electricity_energy_cost import ElectricityEnergyCost
from smart_buildings.smart_control.reward.natural_gas_energy_cost import NaturalGasEnergyCost
from smart_buildings.smart_control.utils import conversion_utils

ROOT=Path(__file__).resolve().parents[1]
SCALARS=('max_electricity_rate','max_natural_gas_rate','productivity_weight','energy_cost_weight','carbon_emission_weight')
MODEL_PATHS=('smart_buildings/smart_control/reward/electricity_energy_cost.py',
 'smart_buildings/smart_control/reward/natural_gas_energy_cost.py',
 'smart_buildings/smart_control/reward/setpoint_energy_carbon_regret.py',
 'smart_buildings/smart_control/utils/constants.py','smart_buildings/smart_control/utils/conversion_utils.py',
 'smart_buildings/smart_control/utils/scenario_generator.py',
 'smart_buildings/smart_control/simulator/simulator_flexible_floor_plan.py')

class ProxyError(ValueError):pass

def require(condition,message):
    if not condition:raise ProxyError(message)

def finite(value,label):
    try:
        require(not isinstance(value,bool),'boolean '+label)
        result=float(value)
    except (TypeError,ValueError) as exc:raise ProxyError('invalid '+label) from exc
    require(math.isfinite(result),'nonfinite '+label)
    return result

@dataclass(frozen=True)
class RewardScales:
    max_electricity_rate:float
    max_natural_gas_rate:float
    productivity_weight:float
    energy_cost_weight:float
    carbon_emission_weight:float

def validate_scales(scales):
    values=[finite(getattr(scales,k),k) for k in SCALARS]
    require(all(v>0 for v in values[:2]) and all(v>=0 for v in values[2:]) and sum(values[2:])>0,'invalid reward scales')
    return values

def utc_stamp(value):
    try:
        stamp=pd.Timestamp(value)
        require(not pd.isna(stamp),'missing timestamp')
        return conversion_utils.proto_to_pandas_timestamp(conversion_utils.pandas_to_proto_timestamp(stamp))
    except (ValueError,TypeError,OverflowError) as exc:raise ProxyError('invalid timestamp') from exc

@lru_cache(maxsize=4096)
def _hour_coefficients(start,scales):
    me,mg,wp,we,wc=validate_scales(scales);end=start+pd.Timedelta(seconds=300)
    e,g=ElectricityEnergyCost(),NaturalGasEnergyCost()
    ec,gc=float(e.cost(start,end,1.)),float(g.cost(start,end,1.))
    eb,gb=float(e.carbon(start,end,1.)),float(g.carbon(start,end,1.))
    cost_den=ec*me+gc*mg;carbon_den=eb*me+gb*mg;total=wp+we+wc
    require(ec>0 and gc>0 and cost_den>0 and carbon_den>0,'unsupported zero fuel rates')
    ae=(we*ec/cost_den+wc*eb/carbon_den)/total
    ag=(we*gc/cost_den+wc*gb/carbon_den)/total
    return {'electric_loss_per_w':ae,'gas_loss_per_w':ag,'electric_to_gas_ratio':ae/ag if ag>0 else None,
        'electric_cost_per_w':ec,'gas_cost_per_w':gc,'electric_carbon_per_w':eb,'gas_carbon_per_w':gb,
        'cost_denominator':cost_den,'carbon_denominator':carbon_den,'weight_sum':total,
        'energy_weight':we,'carbon_weight':wc}

def marginal_coefficients(timestamp,scales):
    validate_scales(scales)
    return dict(_hour_coefficients(utc_stamp(timestamp).floor('h'),scales))

def split_row(row,scales):
    try:
        d=marginal_coefficients(row['timestamp'],scales)
        vals={k:finite(row[k],k) for k in ('electricity_energy_cost','natural_gas_energy_cost','carbon_emitted',
            'normalized_energy_cost','normalized_carbon_emission')}
    except KeyError as exc:raise ProxyError('missing reward CSV field') from exc
    require(all(v>=0 for v in vals.values()),'negative energy meter/component')
    e=vals['electricity_energy_cost']/d['electric_cost_per_w'];g=vals['natural_gas_energy_cost']/d['gas_cost_per_w']
    expected_carbon=e*d['electric_carbon_per_w']+g*d['gas_carbon_per_w']
    expected_cost=(vals['electricity_energy_cost']+vals['natural_gas_energy_cost'])/d['cost_denominator']
    expected_norm_carbon=expected_carbon/d['carbon_denominator']
    require(math.isclose(expected_carbon,vals['carbon_emitted'],rel_tol=2e-6,abs_tol=1e-5),'fuel carbon does not reconcile')
    require(math.isclose(expected_cost,vals['normalized_energy_cost'],rel_tol=2e-6,abs_tol=1e-7),'normalized cost does not reconcile')
    require(math.isclose(expected_norm_carbon,vals['normalized_carbon_emission'],rel_tol=2e-6,abs_tol=1e-7),'normalized carbon does not reconcile')
    return {**d,'electric_power_w':e,'gas_power_w':g,'electric_loss':e*d['electric_loss_per_w'],
        'gas_loss':g*d['gas_loss_per_w'],'carbon_residual':expected_carbon-vals['carbon_emitted']}

def parse_scales(text):
    require(not re.search(r'(?:ElectricityEnergyCost|NaturalGasEnergyCost)\s*(?:\.|:)',text),'custom tariff overrides unsupported')
    values=[]
    for key in SCALARS:
        hits=re.findall(r'^'+key+r'\s*=\s*([0-9.eE+-]+)\s*(?:#.*)?$',text,re.M)
        require(len(hits)==1,'missing/duplicate literal reward scalar: '+key)
        values.append(finite(hits[0],key))
    result=RewardScales(*values);validate_scales(result);return result

def opportunity_budget(mean_loss,electric_loss,gas_loss):
    mean_loss,electric_loss,gas_loss=(finite(v,'budget') for v in (mean_loss,electric_loss,gas_loss))
    require(mean_loss>0 and electric_loss>=0 and gas_loss>=0,'invalid loss budgets')
    fraction=.014705882352941176
    return {'mean_loss':mean_loss,'electric_loss':electric_loss,'gas_loss':gas_loss,
        'electric_share':electric_loss/mean_loss,'gas_share':gas_loss/mean_loss,
        'pump_slack_optimistic_total_relative_bound':(1-1/1.03)*electric_loss/mean_loss,
        'illustrative_dev_fraction':fraction,
        'electric_fraction_needed_for_dev_illustration':fraction*mean_loss/electric_loss if electric_loss else None,
        'gas_fraction_needed_for_dev_illustration':fraction*mean_loss/gas_loss if gas_loss else None,
        'limitation':'Conditional DEV accounting, not a Kaggle score forecast. Pump bound optimistically treats all electricity as pump and keeps gas/comfort fixed.'}

def read_verified_audit(path,kind):
    require(kind in ('r07','r08'),'unsupported audit kind')
    if kind=='r07':from team_tools.report_r07_results import read_audit
    else:from team_tools.report_r08_results import read_audit
    return read_audit(path)

def analyse(audit_path,results_zip,scenarios_dir,kind='r07'):
    from team_tools.analyse_r07_windows import member,csv_rows
    audit=read_verified_audit(audit_path,kind);results_zip=Path(results_zip)
    with results_zip.open('rb') as f:zip_sha=hashlib.file_digest(f,'sha256').hexdigest()
    require(zip_sha==audit['provenance']['results_zip_sha256'],'results ZIP SHA mismatch')
    cases=[];prefix=audit['provenance']['experiment_prefix'];scenarios_dir=Path(scenarios_dir)
    model_hashes={p:hashlib.sha256((ROOT/p).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in MODEL_PATHS}
    with ZipFile(results_zip) as z:
        require(len(z.namelist())==len(set(z.namelist())),'duplicate ZIP names')
        for i,case in enumerate(audit['cases']):
            arm=f'{prefix}-{2*i+1:03}';base=f'raw/{arm}';hashes=case['arm_artifact_sha256']['baseline']
            receipt=json.loads(member(z,base+'/run.json',hashes['receipt_sha256'],8*1024*1024))
            for p,digest in model_hashes.items():require(receipt['numeric_sources_sha256'].get(p)==digest,'model source mismatch: '+p)
            configs=receipt['scenario_configs'];require(len(configs)==1 and configs[0]['scenario']==case['scenario'],'receipt scenario mismatch')
            gin=(scenarios_dir/case['scenario']/'config.gin').read_bytes().replace(b'\r\n',b'\n')
            gin_sha=hashlib.sha256(gin).hexdigest();require(gin_sha==configs[0]['hashes']['config.gin'],'GIN SHA mismatch')
            scales=parse_scales(gin.decode('utf-8'))
            directory=base+'/results/'+case['scenario']+'/team3_flow_pressure_r04'
            summary=json.loads(member(z,directory+'/summary.json',hashes['summary_sha256']))
            require(summary['policy']=='team3_flow_pressure_r04' and summary['total_steps']==8640,'summary policy/steps mismatch')
            require((summary['productivity_weight'],summary['energy_weight'],summary['carbon_weight'])==
                (scales.productivity_weight,scales.energy_cost_weight,scales.carbon_emission_weight),'summary/config weights differ')
            rows=csv_rows(member(z,directory+'/reward_components.csv',hashes['measured_components_sha256']))
            require(len(rows)==8640,'expected8640rows');items=[];ratios=[];regimes=Counter();last=None
            for row in rows:
                stamp=utc_stamp(row['timestamp'])
                require(last is None or (stamp-last).total_seconds()==300,'timestamp gap/duplicate');last=stamp
                value=split_row(row,scales);items.append(value)
                if value['electric_to_gas_ratio'] is not None:ratios.append(value['electric_to_gas_ratio'])
                regimes[(stamp.month,bool(conversion_utils.is_work_day(stamp)),stamp.hour,value['electric_to_gas_ratio'])]+=1
            el=math.fsum(x['electric_loss'] for x in items)/8640;gl=math.fsum(x['gas_loss'] for x in items)/8640
            expected=case['baseline']['weighted_cost_loss']+case['baseline']['weighted_carbon_loss']
            require(math.isclose(el+gl,expected,abs_tol=2e-8,rel_tol=2e-6),'full fuel loss does not reconcile')
            cases.append({'scenario':case['scenario'],'baseline_loss':case['baseline']['loss'],
                'comfort_loss':case['baseline']['weighted_comfort_loss'],'electric_loss':el,'gas_loss':gl,
                'reconciliation_residual':el+gl-expected,'gin_lf_sha256':gin_sha,
                'ratio_min':min(ratios) if ratios else None,'ratio_median':statistics.median(ratios) if ratios else None,
                'ratio_max':max(ratios) if ratios else None,'fixed_proxy':1.9,
                'regimes':[{'month':m,'workday':w,'utc_hour':h,'ratio':r,'steps':n} for (m,w,h,r),n in sorted(regimes.items())]})
    require(len(cases)==5,'expected five cases')
    aggregate=opportunity_budget(math.fsum(c['baseline_loss'] for c in cases)/5,
        math.fsum(c['electric_loss'] for c in cases)/5,math.fsum(c['gas_loss'] for c in cases)/5)
    return {'schema':'reward-proxy-analysis-v1','status':'OFFLINE_ACCOUNTING','cases':cases,'aggregate':aggregate,
        'source':{'input_audit_sha256':audit['input_audit_sha256'],'results_zip_sha256':zip_sha,'model_source_sha256_lf':model_hashes,
            'analysis_source_sha256_lf':hashlib.sha256(Path(__file__).read_bytes().replace(b'\r\n',b'\n')).hexdigest(),
            'baseline':'team3_flow_pressure_r04','timestamp_rule':'CSV timestamp is RewardInfo start; use official protobuf UTC conversion, no minus300s.'},
        'limits':['Offline frozen-training accounting only; GIN never used by inference.',
            'Fuel power inferred from default model tariffs, not a separate electricity/pump measurement.',
            'Requested coil is not instantaneous gas burn: storage/loss and future demand matter.',
            'No candidate rollout, causal intervention, holdout or leaderboard prediction.']}

def export(data,output):
    import csv
    output=Path(output);require(not output.exists() and not output.is_symlink(),'fresh output directory required')
    output.mkdir(parents=True,exist_ok=False)
    (output/'PROXY_ALIGNMENT.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    with (output/'proxy_regimes.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.writer(f);writer.writerow(('scenario','month','workday','utc_hour','steps','electric_to_gas_ratio'))
        for case in data['cases']:
            for r in case['regimes']:writer.writerow((case['scenario'],r['month'],r['workday'],r['utc_hour'],r['steps'],r['ratio']))
    lines=['# R04 proxy versus frozen official reward','',
        '| Case | Fixed proxy | Actual marginal ratio min / median / max | Electrical loss | Gas loss |',
        '|---|---:|---|---:|---:|']
    def ratio_text(value):return 'n/a' if value is None else f'{value:.5f}'
    for c in data['cases']:
        ratios=' / '.join(ratio_text(c[key]) for key in ('ratio_min','ratio_median','ratio_max'))
        lines.append(f"| {c['scenario']} | 1.9 | {ratios} | {c['electric_loss']:.10f} | {c['gas_loss']:.10f} |")
    lines+=['','Aggregate conditional DEV budget:','', '```json',json.dumps(data['aggregate'],indent=2),'```','',*data['limits']]
    (output/'PROXY_ALIGNMENT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    files=sorted(output.iterdir());manifest={'schema':'reward-proxy-export-v1','files_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}
    (output/'export_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--audit',type=Path,required=True)
    p.add_argument('--results-zip',type=Path,required=True);p.add_argument('--scenarios-dir',type=Path,default=ROOT/'smart_buildings/training_scenarios')
    p.add_argument('--kind',choices=('r07','r08'),default='r07');p.add_argument('--output',type=Path,required=True);args=p.parse_args(argv)
    try:export(analyse(args.audit,args.results_zip,args.scenarios_dir,args.kind),args.output)
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,OverflowError,BadZipFile) as exc:
        print('PROXY_ANALYSIS_REJECTED: '+str(exc),file=sys.stderr);return 1
    print('OFFLINE_ACCOUNTING | '+str(args.output/'PROXY_ALIGNMENT.md'));return 0

if __name__=='__main__':raise SystemExit(main())
