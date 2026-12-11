"""Predeclared three-arm Fairbanks screen; no retries or automatic full. AI-assisted."""
from __future__ import annotations
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import numpy as np
from team_tools import pulse_realization as common
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team.research.nmindui_20261209.directional_buffer import Team3DirectionalBufferPolicy

ROOT=common.ROOT
CASE='building_train_1/fairbanks_1'
ARMS=('r04','symmetric_half','directional')
STEPS=2016


def accounting(csv,summary):
    import pandas as pd
    df=pd.read_csv(csv)
    cols=['agent_reward','normalized_productivity_regret','normalized_energy_cost','normalized_carbon_emission','total_occupancy']
    if len(df)!=STEPS or not np.isfinite(df[cols].to_numpy()).all():raise ValueError('incomplete/nonfinite CSV')
    stamps=pd.to_datetime(df.timestamp)
    if stamps.duplicated().any() or not (stamps.diff().dropna().dt.total_seconds()==300).all():raise ValueError('timestamp cadence')
    w=np.array([summary[k] for k in ('productivity_weight','energy_weight','carbon_weight')],dtype=float)
    if not np.isfinite(w).all() or (w<0).any() or w.sum()<=0:raise ValueError('invalid weights')
    parts=df[cols[1:4]].to_numpy()*np.array([-1.,1.,1.])*w/w.sum()
    # RewardResponse independently stores reward and components as float32.
    bound=2*np.finfo(np.float32).eps*(np.abs(parts).sum(axis=1)+np.abs(df.agent_reward))+1e-15
    if not np.all(np.abs(parts.sum(axis=1)+df.agent_reward)<=bound):raise ValueError('reward decomposition')
    loss=-math.fsum(df.agent_reward)/STEPS
    if summary['total_steps']!=STEPS or not math.isfinite(summary['total_reward']) or abs(summary['total_reward']-math.fsum(df.agent_reward))>1e-8:raise ValueError('summary mismatch')
    return dict(loss=loss,weights=w.tolist(),weighted_comfort=float(parts[:,0].mean()),weighted_cost=float(parts[:,1].mean()),weighted_carbon=float(parts[:,2].mean())),df


def common_objective(metrics):
    if any(metrics[a]['weights'] != metrics['r04']['weights'] for a in ARMS):
        raise ValueError('different reward weights across arms')


def gate(metrics,activation):
    b,h,d=(metrics[x] for x in ARMS)
    delta=d['loss']-b['loss'];comfort=d['weighted_comfort']-b['weighted_comfort']
    gain=100.*(b['loss']-d['loss'])/b['loss'] if b['loss']>0 else None
    half_bad=h['weighted_comfort']-b['weighted_comfort']>1e-6
    unique=(half_bad or (d['loss']<h['loss']-1e-7 and d['weighted_comfort']<=h['weighted_comfort']+1e-6))
    active=all(activation[k]>0 for k in ('directional_vs_r04_target_steps','directional_vs_r04_action_steps','directional_vs_half_target_steps','directional_vs_half_action_steps'))
    passed=gain is not None and gain>=.1 and delta<=1e-7 and comfort<=1e-6 and unique and active
    return dict(decision='PASS_FAIRBANKS_ONLY' if passed else 'STOP_NO_PROMOTION',gain_percent=gain,delta_loss=delta,
                delta_weighted_comfort=comfort,directional_contribution_gate=bool(unique),activation_gate=bool(active))


def child(out,arm):
    from smart_buildings import evaluate
    instances=[]
    parent=Team3FlowPreservingPressurePolicy if arm=='r04' else Team3DirectionalBufferPolicy
    class Recorded(parent):
        name='buffer_'+arm
        def reset(self):
            super().reset();self.actions=[];self.discrete=[];self.targets=[];self.margin_sums=np.zeros(2);self.margin_count=0;self.cap_edges=0
        def get_action(self,obs):
            action=super().get_action(obs)
            self.actions.append(action['continuous_action'].copy());self.discrete.append(action['discrete_action'].copy())
            self.targets.append(np.stack(self.debug[1:3]))
            hour,_=self._clock(obs)
            now = bool(obs[self.now_col] > .5) if self.now_col is not None else self.day_start <= hour < self.day_end
            if now and (hour-self.day_start)%24.>=1.:
                low,high=self.debug[1:3]
                eligible=(low>=self.comfort[0])&(high<=self.comfort[1])
                self.margin_sums+=np.array([(low-self.comfort[0])[eligible].sum(),(self.comfort[1]-high)[eligible].sum()])
                self.margin_count+=int(eligible.sum())
                self.cap_edges+=int(((low-self.comfort[0]>=self.MAX_MARGIN-1e-9)&eligible).sum()+((self.comfort[1]-high>=self.MAX_MARGIN-1e-9)&eligible).sum())
            return action
    def factory(meta,action_spec=None):
        p=Recorded(meta,action_spec,**({} if arm=='r04' else {'buffer_mode':arm}));instances.append(p);return p
    before=evaluate.POLICY_MAP;start=time.monotonic();cpu=time.process_time();error=None
    try:
        evaluate.POLICY_MAP={arm:factory}
        building,weather=CASE.split('/')
        evaluate.main(['--policies',arm,'--scenarios-dir',str(out/'staged'),'--buildings',building,'--weathers',weather,'--steps',str(STEPS),'--results-dir',str(out/arm/'results')])
        if len(instances)!=1 or instances[0].k!=STEPS or instances[0].stats.get('guarded_steps',0):raise ValueError('step/guard/instance contract')
    except BaseException as exc:
        error=f'{type(exc).__name__}: {exc}';raise
    finally:
        evaluate.POLICY_MAP=before
        if len(instances)==1:
            p=instances[0]
            np.savez_compressed(out/arm/'actions.npz',continuous=np.asarray(p.actions),discrete=np.asarray(p.discrete),targets=np.asarray(p.targets))
            common.write(out/arm/'child.json',dict(status='COMPLETE' if error is None else 'FAILED',error=error,steps=p.k,
                guarded_steps=p.stats.get('guarded_steps',0),diagnostics=p.experiment_diagnostics(),wall_s=time.monotonic()-start,cpu_s=time.process_time()-cpu,
                actual_margin_zone_samples=p.margin_count,actual_heat_margin_mean_K=float(p.margin_sums[0]/max(1,p.margin_count)),
                actual_cool_margin_mean_K=float(p.margin_sums[1]/max(1,p.margin_count)),actual_cap_edges=p.cap_edges))


def run(out):
    import importlib.metadata
    import platform
    out=out.resolve();out.mkdir(parents=True,exist_ok=False);start=time.monotonic()
    receipt=dict(status='STARTED',source_sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        source_tree=subprocess.check_output(['git','rev-parse','HEAD^{tree}'],cwd=ROOT,text=True).strip(),case=CASE,arms=ARMS,steps=STEPS,
        per_arm_budget_s=600,total_budget_s=1800,workers=1,threads=1,retries=0,
        runtime={'python':platform.python_version(),**{n:importlib.metadata.version(n) for n in ('numpy','numba','pandas')}})
    common.write(out/'receipt.json',receipt)
    try:
        if subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=ROOT,text=True).strip():raise ValueError('commit source first')
        source=common.source_pins();previous=common.CASE
        try:
            common.CASE=CASE;inputs,staged=common.stage(out)
        finally:common.CASE=previous
        common.write(out/'pins.json',dict(source=source,inputs=inputs,staged=staged))
        metrics={};frames={};actions={};children={}
        for arm in ARMS:
            dest=out/arm;dest.mkdir()
            remaining=1800-(time.monotonic()-start)
            if remaining<=0:raise TimeoutError('total budget')
            with (dest/'evaluator.log').open('x') as log:
                result=subprocess.run([sys.executable,'-B','-m','team_tools.directional_buffer_pilot','--child',arm,'--output',str(out)],
                    cwd=ROOT,env={**os.environ,**common.THREADS,'PYTHONHASHSEED':'0','MPLBACKEND':'Agg'},stdout=log,stderr=subprocess.STDOUT,timeout=min(600.,remaining))
            c=json.loads((dest/'child.json').read_text());children[arm]=c
            if result.returncode or c['status']!='COMPLETE' or c['steps']!=STEPS or c['guarded_steps']:raise ValueError('invalid child')
            paths=list((dest/'results').rglob('reward_components.csv'))
            if len(paths)!=1:raise ValueError('ambiguous results')
            metrics[arm],frames[arm]=accounting(paths[0],json.loads(paths[0].with_name('summary.json').read_text()))
            actions[arm]=dict(np.load(dest/'actions.npz'))
            if any(a.shape[0]!=STEPS or not np.isfinite(a).all() for a in actions[arm].values()):raise ValueError('invalid actions')
        if common.source_pins()!=source or any(common.digest(ROOT/p)!=h for p,h in inputs.items()) or any(common.digest(out/p)!=h for p,h in staged.items()):raise ValueError('changed source/input')
        for arm in ARMS[1:]:
            if not frames['r04'].timestamp.equals(frames[arm].timestamp) or not frames['r04'].total_occupancy.equals(frames[arm].total_occupancy):raise ValueError('unpaired timestamps/occupancy')
        common_objective(metrics)
        activation={}
        for other,label in (('r04','r04'),('symmetric_half','half')):
            x,y=actions['directional'],actions[other]
            activation[f'directional_vs_{label}_target_steps']=int(np.any(x['targets']!=y['targets'],axis=(1,2)).sum())
            activation[f'directional_vs_{label}_action_steps']=int((np.any(x['continuous']!=y['continuous'],axis=1)|np.any(x['discrete']!=y['discrete'],axis=1)).sum())
        receipt.update(status='COMPLETE',integrity='VERIFIED_PILOT_ONLY',metrics=metrics,children=children,activation=activation,gate=gate(metrics,activation))
    except BaseException as exc:
        receipt.update(status='FAILED',failure=f'{type(exc).__name__}: {exc}')
    finally:
        receipt.update(wall_s=time.monotonic()-start,files={str(p.relative_to(out)):common.digest(p) for p in out.rglob('*') if p.is_file() and p.name!='receipt.json'})
        common.write(out/'receipt.json',receipt)
    print(receipt['status'],receipt.get('gate',{}),out/'receipt.json',flush=True)
    return 0 if receipt['status']=='COMPLETE' else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--child',choices=ARMS);a=parser.parse_args()
    if a.child:child(a.output.resolve(),a.child);return 0
    return run(a.output)

if __name__=='__main__':raise SystemExit(main())
