"""Bounded one-week R04/R18 pilot. Never a full-suite promotion decision."""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

from team_tools.run_r06_shadow import ROOT,CASES,THREAD_LIMITS,stage_scenario,source_pin,digest,write_json,bounded

POLICIES=('team3_flow_pressure_r04','team3_occupancy_rearm_r18')
EXTRA=('team/evaluate_nmindui_r18.py','tests/test_r18_occupancy_rearm.py',
       'tests/test_r18_runner.py','tests/test_r18_pilot_provenance.py','tests/test_r18_packaging.py')


def pins():
    import hashlib
    tools=[p for p in (ROOT/'team_tools').rglob('*.py')
           if not {'results','__pycache__'} & set(p.parts)]
    paths=[*(ROOT/p for p in EXTRA),*tools]
    return {**source_pin(),**{p.relative_to(ROOT).as_posix():
        hashlib.sha256(p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in paths}}


def runtime_metadata():
    import importlib.metadata
    import platform
    return {'python':platform.python_version(),'platform':platform.platform(),
        **{n:importlib.metadata.version(n) for n in ('numpy','numba','pandas')},
        'workers':1,'threads':1,'retries':0}


def child(args):
    from smart_buildings import evaluate
    from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
    from team.research.nmindui_20261209.occupancy_rearm import Team3OccupancyRearmPolicy
    cls=dict(zip(POLICIES,(Team3FlowPreservingPressurePolicy,Team3OccupancyRearmPolicy)))[args.policy]
    instances=[]
    def factory(meta,action_spec=None):
        p=cls(meta,action_spec);instances.append(p);return p
    old=evaluate.POLICY_MAP;started,cpu=time.monotonic(),time.process_time();status='FAILED';error=None
    try:
        evaluate.POLICY_MAP={args.policy:factory}
        building,weather=CASES[args.case].split('/')
        evaluate.main(['--policies',args.policy,'--scenarios-dir',str(args.output/'staged'),
            '--buildings',building,'--weathers',weather,'--steps',str(args.steps),
            '--results-dir',str(args.output/args.policy/'results')])
        if len(instances)!=1 or instances[0].k!=args.steps:raise ValueError('wrong policy instance/step count')
        status='PILOT_ARM_COMPLETE'
    except BaseException as exc:
        error=f'{type(exc).__name__}: {exc}';raise
    finally:
        evaluate.POLICY_MAP=old
        write_json(args.output/args.policy/'child-receipt.json',{'status':status,'failure':error,
            'steps':args.steps,'diagnostics':instances[0].experiment_diagnostics() if len(instances)==1 else None,
            'guarded_action_steps':int(instances[0].stats.get('guarded_steps',0)) if len(instances)==1 else None,
            'wall_s':time.monotonic()-started,'process_cpu_s':time.process_time()-cpu})

def run(args):
    from team_tools.analyse_r07_windows import partition_pair
    from team_tools.audit_r09_pilot import reconcile_summary
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False);args.output=out
    started=time.monotonic();snapshot=pins();inputs={};staged={}
    summary={'schema':'r18-pilot-v1','status':'RUNNING','steps_per_arm':args.steps,'scenario':CASES[args.case],
        'source_sha':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'policies':POLICIES,'arms':[],'failure':None,'scope':'PILOT_ONLY_NOT_FULL_SUITE','workers':1,'threads':1,'runtime':runtime_metadata()}
    write_json(out/'pilot-summary.json',summary)
    try:
        from team_tools.audit_r18_pilot import source_archive,verify_source_inventory
        verify_source_inventory(snapshot,source_archive(summary['source_sha']),ROOT)
        inputs=stage_scenario(ROOT,CASES[args.case],out/'staged'/CASES[args.case])
        staged={str(p.relative_to(out)):digest(p) for p in (out/'staged').rglob('*') if p.is_file()}
        write_json(out/'source-input-pins.json',{'source':snapshot,'inputs':inputs,'staged':staged})
        parsed=[];weights=[]
        for policy in POLICIES:
            folder=out/policy;folder.mkdir();remaining=args.max_wall_seconds-(time.monotonic()-started)
            if remaining<=0:raise TimeoutError('pilot wall budget exhausted')
            print(f'PILOT {policy}: {args.steps} steps, {folder / "evaluator.log"}',flush=True)
            cmd=[sys.executable,'-B','-m','team_tools.run_r18_pilot','--_child','--policy',policy,
                '--case',args.case,'--steps',str(args.steps),'--output',str(out)]
            with (folder/'evaluator.log').open('x',encoding='utf-8') as f:
                p=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,
                    env={**os.environ,**THREAD_LIMITS,'PYTHONHASHSEED':'0','MPLBACKEND':'Agg','PYTHONUNBUFFERED':'1'},
                    timeout=min(args.timeout_seconds,remaining),check=False)
            receipt=json.loads((folder/'child-receipt.json').read_text())
            if p.returncode or receipt['status']!='PILOT_ARM_COMPLETE':raise RuntimeError('pilot arm failed')
            if receipt['guarded_action_steps']!=0:raise ValueError('guarded policy action')
            result=folder/'results'/CASES[args.case]/policy
            raw=json.loads((result/'summary.json').read_text())
            if raw['total_steps']!=args.steps:raise ValueError('wrong summary steps')
            w=tuple(float(raw[k]) for k in ('productivity_weight','energy_weight','carbon_weight'))
            with (result/'reward_components.csv').open(newline='',encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
            if len(rows)!=args.steps:raise ValueError('wrong reward rows')
            reconcile_summary(raw,rows,policy,args.steps)
            parsed.append(rows);weights.append(w)
            summary['arms'].append({'policy':policy,**receipt,'summary_sha256':digest(result/'summary.json'),
                'reward_csv_sha256':digest(result/'reward_components.csv'),'receipt_sha256':digest(folder/'child-receipt.json')})
            write_json(out/'pilot-summary.json',summary)
        if weights[0]!=weights[1]:raise ValueError('paired weights differ')
        accounting=partition_pair(parsed[0],parsed[1],weights[0])
        if pins()!=snapshot:raise ValueError('source changed during pilot')
        if any(digest(ROOT/p)!=h for p,h in inputs.items()) or any(digest(out/p)!=h for p,h in staged.items()):
            raise ValueError('input changed during pilot')
        d=summary['arms'][1]['diagnostics']
        from team_tools.run_nmindui_r18 import valid_rearm
        if not valid_rearm(d,args.steps):raise ValueError('invalid R18 diagnostic')
        summary.update(status='PILOT_COMPLETE',accounting=accounting,
            activation=d['r18_released_zone_steps']>0,recommendation='REQUIRES_FULL_SUITE_NOT_PROMOTED')
    except (Exception,KeyboardInterrupt) as exc:
        summary.update(status='PILOT_FAILED',failure=f'{type(exc).__name__}: {exc}')
    finally:
        summary['wall_s']=time.monotonic()-started;write_json(out/'pilot-summary.json',summary)
    print(summary['status']+' | '+str(out/'pilot-summary.json'),flush=True)
    return 0 if summary['status']=='PILOT_COMPLETE' else 1

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case',choices=CASES,default='fairbanks');p.add_argument('--steps',type=int,choices=(288,2016),default=2016)
    p.add_argument('--timeout-seconds',type=bounded(900),default=600)
    p.add_argument('--max-wall-seconds',type=bounded(1800),default=1200)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--_child',action='store_true',help=argparse.SUPPRESS)
    p.add_argument('--policy',choices=POLICIES,help=argparse.SUPPRESS)
    args=p.parse_args()
    if args._child:child(args);return 0
    return run(args)

if __name__=='__main__':raise SystemExit(main())
