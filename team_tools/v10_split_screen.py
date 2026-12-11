"""One frozen factorial on the team R04 trim, externally tuned V10 blocks."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from team.research.nmindui_20261209.v10_split import split_policy
from team_tools import pulse_realization as io
from team_tools.directional_buffer_pilot import accounting
from team_tools.upstream_factorial import CASES, PUBLIC_CELL, load_v10

ARMS = ('neither', 'observer', 'decision', 'both')


def child(out, source, case, arm, build_policy=split_policy):
    from smart_buildings import evaluate
    instances = []
    cls = build_policy(load_v10(source), arm)
    def factory(meta, spec):
        p = cls(meta, spec)
        instances.append(p)
        return p
    start, cpu = time.monotonic(), time.process_time()
    evaluate.POLICY_MAP = {arm: factory}
    building, weather = CASES[case].split('/')
    evaluate.main(['--policies',arm,'--scenarios-dir',str(out/'staged'),'--buildings',building,
                   '--weathers',weather,'--steps','2016','--results-dir',str(out/arm)])
    p, = instances
    guards = p.stats.get('guarded_steps',0) + p.controller_errors + sum(p._sanitize.fixes.values())
    if p.k != 2016 or guards or p.sense_dead:
        raise ValueError('step or guard contract failed')
    io.write(out/arm/'child.json',dict(steps=p.k,guards=guards,trims=p.trim_count,
             cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,diagnostics=p.experiment_diagnostics()))


def run(out, source, case, arms):
    start = time.monotonic()
    out.mkdir(parents=True, exist_ok=False)
    receipt = dict(case=CASES[case], steps=2016, arms=arms, workers=1,threads=1,retries=0,
                   arm_s=600,budget_s=600*len(arms),source=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip())
    io.write(out/'receipt.json',{**receipt,'status':'STARTED'})
    try:
        if subprocess.check_output(['git','status','--porcelain','--untracked-files=no']).strip() or io.digest(source)!=PUBLIC_CELL:
            raise ValueError('source changed')
        code=io.source_pins()
        io.CASE=CASES[case]
        inputs, staged=io.stage(out)
        io.write(out/'pins.json',dict(source=code,public_cell=PUBLIC_CELL,inputs=inputs,staged=staged))
        metrics, diagnostics={},{}
        reference=None
        for arm in arms:
            with (out/(arm+'.log')).open('x') as log:
                subprocess.run([sys.executable,'-B','-m','team_tools.v10_split_screen',str(out),str(source),'--case',case,'--child',arm],
                               check=True,timeout=min(600,receipt['budget_s']-(time.monotonic()-start)),
                               env={**os.environ,**io.THREADS,'PYTHONHASHSEED':'0','MPLBACKEND':'Agg'},stdout=log,stderr=subprocess.STDOUT)
            csv,=(out/arm).rglob('reward_components.csv')
            metrics[arm],df=accounting(csv,json.loads(csv.with_name('summary.json').read_bytes()))
            labels=df[['timestamp','total_occupancy']]
            if reference is not None and not reference.equals(labels):raise ValueError('unpaired')
            reference=labels
            diagnostics[arm]=json.loads((out/arm/'child.json').read_bytes())
        if len({tuple(v['weights']) for v in metrics.values()})!=1:raise ValueError('objective')
        if code!=io.source_pins() or io.digest(source)!=PUBLIC_CELL:raise ValueError('source changed')
        if any(io.digest(io.ROOT/p)!=v for p,v in inputs.items()) or any(io.digest(out/p)!=v for p,v in staged.items()):raise ValueError('input changed')
        gates={}
        for arm in set(arms)&{'decision','observer'}:
            a,b=metrics['neither'],metrics[arm]
            loss=b['loss']-a['loss']
            comfort=b['weighted_comfort']-a['weighted_comfort']
            gain=-100*loss/a['loss']
            gates[arm]=dict(delta_loss=loss,delta_comfort=comfort,gain_percent=gain,
                passed=bool(loss<=1e-7 and comfort<=1e-6 and (case!='fairbanks' or (gain>=.1 and diagnostics[arm]['trims']>0))))
        receipt.update(status='COMPLETE',metrics=metrics,children=diagnostics,gates=gates)
    except BaseException as exc:
        receipt.update(status='FAILED',error=str(exc))
        raise
    finally:
        receipt.update(wall_s=time.monotonic()-start,files={str(p.relative_to(out)):io.digest(p) for p in out.rglob('*') if p.is_file() and p.name!='receipt.json'})
        io.write(out/'receipt.json',receipt)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('source',type=Path)
    parser.add_argument('--case',choices=CASES,default='fairbanks')
    parser.add_argument('--child',choices=ARMS)
    parser.add_argument('--candidate',choices=['observer','decision'])
    args=parser.parse_args()
    out,source=args.out.resolve(),args.source.resolve()
    if args.child:child(out,source,args.case,args.child)
    elif args.case=='atlanta' and not args.candidate:parser.error('specify passing block')
    else:run(out,source,args.case,ARMS if args.case=='fairbanks' else ('neither',args.candidate))
