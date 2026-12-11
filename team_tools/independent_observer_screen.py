"""Reuse audited diagonal arms, run two prospective off-diagonal arms."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from team_tools import pulse_realization as io
from team_tools.directional_buffer_pilot import accounting
from team_tools.v10_split_screen import CASES, PUBLIC_CELL, child
from team.research.nmindui_20261209.independent_observer import independent_observer_policy

ROLES = {'sense_only':('neither','observer'), 'plan_only':('observer','neither')}


def make_policy(external_policy, arm):
    return independent_observer_policy(external_policy, *ROLES[arm])


def run(out, source, reference, case, selected, *, roles=ROLES, runner="team_tools.independent_observer_screen", activation="independent_sense_steps"):
    started=time.monotonic()
    out.mkdir(parents=True,exist_ok=False)
    previous_file=reference/('reconciliation.json' if case=='fairbanks' else 'receipt.json')
    previous=json.loads(previous_file.read_text())
    prior_pins=json.loads((reference/'pins.json').read_text())
    arms=list(roles) if case=='fairbanks' else [selected]
    if previous['status'] not in ('RECONCILED_COMPLETE','COMPLETE') or not all(arms):
        raise ValueError('missing reference or candidate')
    receipt=dict(source=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                 parent_receipt_sha256=io.digest(previous_file),status='STARTED',arms=arms,workers=1,threads=1,retries=0)
    io.write(out/'receipt.json',receipt)
    try:
        if subprocess.check_output(['git','status','--porcelain','--untracked-files=no']).strip() or io.digest(source)!=PUBLIC_CELL:
            raise ValueError('source mismatch')
        own=io.source_pins()
        # Numerical and simulator dependencies of the two reference arms stay identical.
        for p,h in prior_pins['source'].items():
            if p!='team_tools/v10_split_screen.py' and own.get(p)!=h:raise ValueError(p)
        io.CASE=CASES[case]
        inputs,staged=io.stage(out)
        if inputs!=prior_pins['inputs'] or staged.keys()!=prior_pins['staged'].keys():raise ValueError('inputs differ')
        for name,h in staged.items():
            pair=reference/name
            if io.digest(pair)!=prior_pins['staged'][name]:raise ValueError(name)
            if name.endswith('config.gin'):
                if (out/name).read_text().replace(str(out),'STAGE_ROOT')!=pair.read_text().replace(str(reference),'STAGE_ROOT'):
                    raise ValueError('staged configuration mismatch')
            elif io.digest(pair)!=h:raise ValueError(name)
        io.write(out/'pins.json',dict(source=own,inputs=inputs,staged=staged,public_cell=PUBLIC_CELL))
        metrics,children={},{}
        rows=None
        for arm in ('neither','observer',*arms):
            directory=reference if arm not in arms else out
            if arm in arms:
                with (out/(arm+'.log')).open('x') as log:
                    subprocess.run([sys.executable,'-B','-m',runner,str(out),str(source),str(reference),'--case',case,'--child',arm],
                        env={**os.environ,**io.THREADS,'PYTHONHASHSEED':'0','MPLBACKEND':'Agg'},stdout=log,stderr=subprocess.STDOUT,
                        check=True,timeout=min(600,600*len(arms)-(time.monotonic()-started)))
            csv,=(directory/arm).rglob('reward_components.csv')
            meta=csv.with_name('summary.json');ch=directory/arm/'child.json'
            if directory==reference:
                for path in (csv,meta,ch):
                    if io.digest(path)!=previous['files'][str(path.relative_to(directory))]:raise ValueError('reference artifact')
            metrics[arm],frame=accounting(csv,json.loads(meta.read_bytes()))
            labels=frame[['timestamp','total_occupancy']]
            if rows is not None and not labels.equals(rows):raise ValueError('unpaired labels')
            rows=labels;children[arm]=json.loads(ch.read_bytes())
            if children[arm]['steps']!=2016 or children[arm]['guards']!=0:raise ValueError('reference guard/steps')
        if len({tuple(v['weights']) for v in metrics.values()})!=1:raise ValueError('weights')
        if own!=io.source_pins() or io.digest(source)!=PUBLIC_CELL or any(io.digest(io.ROOT/p)!=v for p,v in inputs.items()) or any(io.digest(out/p)!=v for p,v in staged.items()):raise ValueError('pins changed')
        gates={}
        for arm in arms:
            base,c=metrics['neither'],metrics[arm]
            loss=c['loss']-base['loss'];comfort=c['weighted_comfort']-base['weighted_comfort'];gain=-100*loss/base['loss']
            passed=(loss<=1e-7 and comfort<=1e-6)
            if case=='fairbanks':passed=passed and gain>=.1 and c['loss']<metrics['observer']['loss']-1e-7 and children[arm]['diagnostics'][activation]>0
            gates[arm]=dict(passed=bool(passed),gain_percent=gain,delta_loss=loss,delta_comfort=comfort)
        receipt.update(status='COMPLETE',metrics=metrics,children=children,gates=gates)
    except BaseException as exc:
        receipt.update(status='FAILED',error=str(exc));raise
    finally:
        receipt.update(wall_s=time.monotonic()-started,files={str(p.relative_to(out)):io.digest(p) for p in out.rglob('*') if p.is_file() and p.name!='receipt.json'})
        io.write(out/'receipt.json',receipt)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('out','source','reference'):parser.add_argument(key,type=Path)
    parser.add_argument('--case',choices=CASES,default='fairbanks')
    parser.add_argument('--child',choices=ROLES)
    parser.add_argument('--candidate',choices=ROLES)
    a=parser.parse_args()
    if a.child:child(a.out.resolve(),a.source.resolve(),a.case,a.child,make_policy)
    else:run(a.out.resolve(),a.source.resolve(),a.reference.resolve(),a.case,a.candidate)
