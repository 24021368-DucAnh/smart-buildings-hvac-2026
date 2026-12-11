"""Four-arm attributed V10 transfer screen. Run from the frozen checkout.

Supply the public notebook's exact controller cell as a local file. Never
modify the downloaded code. The optional team intervention only trims the
selected air-handler plan, identically to R04.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np

from team_tools import directional_buffer_pilot as accounting
from team_tools import pulse_realization as common
from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy, trim_pressure

PUBLIC_CELL = 'e7b3e6b31713fa2a92ce1bad07d84d973219d634d61fffb4c060e9ac3ff8bbf5'
ARMS = ('old','old_trim','v10','v10_trim')
CASES = {'fairbanks':'building_train_1/fairbanks_1','atlanta':'building_train_5/atlanta_6'}


def load_v10(source):
    if common.digest(source) != PUBLIC_CELL:
        raise ValueError('V10 cell differs from frozen source')
    spec = importlib.util.spec_from_file_location('public_v10_policy',source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.SafePolicy


def evaluate_arm(args):
    from smart_buildings import evaluate
    if args.child in ('old','old_trim'):
        parent = Team3HeatBalancePolicy if args.child == 'old' else Team3FlowPreservingPressurePolicy
    else:
        parent = load_v10(args.public)
    result = []
    class Recorded(parent):
        name = args.child
        def _dispatch(self,*params):
            plan = super()._dispatch(*params)
            if args.child == 'v10_trim' and plan['run']:
                pressure,dampers = trim_pressure(plan['pressure'],plan['damper'],floor_pa=self.PRESSURE_FLOOR)
                if pressure < plan['pressure']:
                    self.new_trims = getattr(self,'new_trims',0)+1
                    return {**plan,'pressure':pressure,'damper':dampers}
            return plan
    def factory(*a,**kw):
        policy = Recorded(*a,**kw)
        result.append(policy)
        return policy
    start=time.monotonic()
    cpu=time.process_time()
    evaluate.POLICY_MAP={args.child:factory}
    building,weather=CASES[args.case].split('/')
    evaluate.main(['--policies',args.child,'--scenarios-dir',str(args.output/'staged'),'--buildings',building,
                   '--weathers',weather,'--steps','2016','--results-dir',str(args.output/args.child)])
    policy,=result
    guards=policy.stats.get('guarded_steps',0)+getattr(policy,'controller_errors',0)
    if hasattr(policy,'_sanitize'):
        guards+=sum(policy._sanitize.fixes.values())
    if policy.k!=2016 or guards:raise ValueError('step/guard contract')
    common.write(args.output/args.child/'child.json',dict(steps=policy.k,guards=guards,wall_s=time.monotonic()-start,
                 cpu_s=time.process_time()-cpu,trims=getattr(policy,'new_trims',getattr(policy,'trimmed_plans',0)),
                 diagnostics=policy.experiment_diagnostics()))


def run(args):
    out=args.output
    out.mkdir(parents=True,exist_ok=False)
    start=time.monotonic()
    if subprocess.check_output(['git','status','--porcelain','--untracked-files=no']).strip():raise ValueError('dirty source')
    if common.digest(args.public)!=PUBLIC_CELL:raise ValueError('unexpected public cell')
    common.CASE=CASES[args.case]
    source=common.source_pins()
    inputs,staged=common.stage(out)
    common.write(out/'pins.json',dict(source=source,inputs=inputs,staged=staged,public_cell=PUBLIC_CELL))
    receipt=dict(status='STARTED',source=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 case=common.CASE,arms=ARMS,arm_budget_s=600,total_budget_s=2400,workers=1,threads=1,retries=0)
    common.write(out/'receipt.json',receipt)
    rows={}
    children={}
    try:
        reference=None
        for arm in ARMS:
            with (out/(arm+'.log')).open('x') as log:
                subprocess.run([sys.executable,'-B','-m','team_tools.upstream_factorial',str(out),str(args.public),'--case',args.case,'--child',arm],
                               env={**os.environ,**common.THREADS,'PYTHONHASHSEED':'0','MPLBACKEND':'Agg'},stdout=log,stderr=subprocess.STDOUT,
                               timeout=min(600,2400-(time.monotonic()-start)),check=True)
            csv,=(out/arm).rglob('reward_components.csv')
            rows[arm],df=accounting.accounting(csv,json.loads(csv.with_name('summary.json').read_text()))
            paired=df[['timestamp','total_occupancy']]
            if reference is None:reference=paired
            elif not paired.equals(reference):raise ValueError('pair mismatch')
            children[arm]=json.loads((out/arm/'child.json').read_text())
        if len({tuple(row['weights']) for row in rows.values()})!=1:raise ValueError('objective mismatch')
        if source!=common.source_pins() or common.digest(args.public)!=PUBLIC_CELL:raise ValueError('source changed')
        if any(common.digest(common.ROOT/p)!=h for p,h in inputs.items()) or any(common.digest(out/p)!=h for p,h in staged.items()):raise ValueError('inputs changed')
        def delta(a,b):
            return dict(delta_loss=rows[b]['loss']-rows[a]['loss'],delta_comfort=rows[b]['weighted_comfort']-rows[a]['weighted_comfort'],
                        gain_percent=100*(rows[a]['loss']-rows[b]['loss'])/rows[a]['loss'])
        whole=delta('old_trim','v10_trim')
        marginal=delta('v10','v10_trim')
        passed=whole['delta_loss']<=1e-7 and whole['delta_comfort']<=1e-6
        if args.case=='fairbanks':
            passed=passed and whole['gain_percent']>=.1 and children['v10_trim']['trims']>0
        receipt.update(status='COMPLETE',metrics=rows,children=children,old_trim=delta('old','old_trim'),
                       upstream=delta('old','v10'),new_trim=marginal,whole=whole,gate='PASS' if passed else 'STOP')
    finally:
        if receipt['status']!='COMPLETE':receipt['status']='FAILED'
        receipt.update(wall_s=time.monotonic()-start,files={str(p.relative_to(out)):common.digest(p) for p in out.rglob('*') if p.is_file() and p.name!='receipt.json'})
        common.write(out/'receipt.json',receipt)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('public',type=Path)
    parser.add_argument('--child',choices=ARMS)
    parser.add_argument('--case',choices=CASES,default='fairbanks')
    args=parser.parse_args()
    args.output=args.output.resolve()
    args.public=args.public.resolve()
    evaluate_arm(args) if args.child else run(args)
