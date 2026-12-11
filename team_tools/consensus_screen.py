"""Bounded paired pilot for partial departure identification (AI-assisted)."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from team_tools import directional_buffer_pilot as accounting
from team_tools import pulse_realization as common
from team.research.nmindui_20261209.departure_consensus import Team3DepartureConsensusPolicy

parser = argparse.ArgumentParser()
parser.add_argument('output', type=Path)
parser.add_argument('--case', choices=['fairbanks','atlanta'], default='fairbanks')
parser.add_argument('--child', choices=['r04','consensus'])
args = parser.parse_args()
out = args.output.resolve()
case = {'fairbanks':'building_train_1/fairbanks_1','atlanta':'building_train_2/atlanta_6'}[args.case]

def child():
    from smart_buildings import evaluate
    import numpy as np
    from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
    cls = Team3FlowPreservingPressurePolicy if args.child == 'r04' else Team3DepartureConsensusPolicy
    policies = []
    actions = []
    class Recorded(cls):
        def get_action(self, obs):
            action = super().get_action(obs)
            actions.append(np.concatenate([action['continuous_action'],action['discrete_action']]))
            return action
    def factory(*a, **kw):
        policy = Recorded(*a, **kw)
        policies.append(policy)
        return policy
    start = time.monotonic()
    cpu = time.process_time()
    evaluate.POLICY_MAP = {args.child: factory}
    building, weather = case.split('/')
    evaluate.main(['--policies',args.child,'--scenarios-dir',str(out/'staged'),'--buildings',building,
                   '--weathers',weather,'--steps','2016','--results-dir',str(out/args.child)])
    policy, = policies
    assert policy.k == len(actions) == 2016 and policy.stats.get('guarded_steps',0) == 0
    assert np.isfinite(actions).all()
    np.save(out/args.child/'actions.npy',actions)
    common.write(out/args.child/'child.json',dict(steps=policy.k,guards=0,diagnostics=policy.experiment_diagnostics(),
                 wall_s=time.monotonic()-start,cpu_s=time.process_time()-cpu))

def run():
    import numpy as np
    out.mkdir(exist_ok=False,parents=True)
    start = time.monotonic()
    assert not subprocess.check_output(['git','status','--porcelain','--untracked-files=no']).strip()
    source = common.source_pins()
    common.CASE = case
    inputs, staged = common.stage(out)
    common.write(out/'pins.json',dict(source=source,inputs=inputs,staged=staged))
    receipt = dict(status='STARTED',case=case,source=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
                   steps=2016,arm_budget=600,total_budget=1200,threads=1,workers=1,retries=0)
    common.write(out/'receipt.json',receipt)
    try:
        rows = {}
        frames = {}
        for arm in ('r04','consensus'):
            with (out/(arm+'.log')).open('x') as log:
                subprocess.run([sys.executable,'-B','-m','team_tools.consensus_screen',str(out),'--case',args.case,'--child',arm],
                               env={**os.environ,**common.THREADS,'PYTHONHASHSEED':'0','MPLBACKEND':'Agg'},
                               stdout=log,stderr=subprocess.STDOUT,check=True,timeout=min(600,1200-(time.monotonic()-start)))
            path, = (out/arm).rglob('reward_components.csv')
            rows[arm],frames[arm] = accounting.accounting(path,json.loads(path.with_name('summary.json').read_text()))
        assert common.source_pins()==source and all(common.digest(common.ROOT/p)==h for p,h in inputs.items())
        assert all(common.digest(out/p)==h for p,h in staged.items())
        b,c = rows.values()
        assert b['weights']==c['weights']
        assert frames['r04'][['timestamp','total_occupancy']].equals(frames['consensus'][['timestamp','total_occupancy']])
        gain = 100*(b['loss']-c['loss'])/b['loss']
        action_steps = int(np.any(np.load(out/'r04/actions.npy')!=np.load(out/'consensus/actions.npy'),axis=1).sum())
        activation = json.loads((out/'consensus/child.json').read_text())['diagnostics']['new_releases']
        passed = c['loss']-b['loss']<=1e-7 and c['weighted_comfort']-b['weighted_comfort']<=1e-6
        if args.case=='fairbanks':
            passed = passed and gain>=.1 and activation>0 and action_steps>0
        receipt.update(status='COMPLETE',metrics=rows,gain_percent=gain,action_steps=action_steps,
                       extra_release_events=activation,gate='PASS' if passed else 'STOP')
    except BaseException as exc:
        receipt.update(status='FAILED',failure=str(exc))
        raise
    finally:
        receipt.update(wall_s=time.monotonic()-start,files={str(p.relative_to(out)):common.digest(p) for p in out.rglob('*') if p.is_file() and p.name!='receipt.json'})
        common.write(out/'receipt.json',receipt)
if __name__=='__main__':
    child() if args.child else run()
