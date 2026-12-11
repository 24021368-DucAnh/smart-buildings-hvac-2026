"""One action-preserving, source-bound M29 pulse-realization study. AI-assisted."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import time

import numpy as np
from team.research.nmindui_20261209.recovered_pulse import Team3RecoveredPulsePolicy

ROOT=Path(__file__).resolve().parents[1]
CASE='building_train_2/denver_8'
THREADS={k:'1' for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS','NUMEXPR_NUM_THREADS')}


def valid_coast_label(event):
    """An ON-affected measured temperature cannot label a coast counterfactual."""
    reading=event.get('coast_reading')
    return (event.get('next_run')==0 and reading is not None
            and bool(np.isfinite(reading).all()) and bool(np.isfinite(event['coast']).all()))


def miss(prediction,low,high):
    return float(np.sum(np.maximum(low-prediction,0.)+np.maximum(prediction-high,0.)))


class PulseRealizationPolicy(Team3RecoveredPulsePolicy):
    """Record only; verify every returned action against a separate exact parent."""
    name=Team3RecoveredPulsePolicy.name

    def __init__(self,metadata,action_spec=None):
        super().__init__(metadata,action_spec)
        self.reference=Team3RecoveredPulsePolicy(metadata,action_spec)

    def reset(self):
        super().reset()
        self.events=[];self.identity_checks=0;self.diagnostic_errors=0
        self.observations=[];self.actions=[];self.discrete=[]
        if hasattr(self,'reference'):self.reference.reset()

    def _match_readings(self,reading):
        for event in self.events:
            group=np.asarray(event['group'],dtype=int)
            if self.k==event['step']+2:event['first_reading']=reading[group].copy()
            if self.k==event['step']+3:
                event['coast_reading']=reading[group].copy()
                event['off_counterfactual_observed']=valid_coast_label(event)

    def get_action(self,obs):
        # Match physical readings only, never the parent's repaired backup.
        raw=np.asarray(obs)[self.temp_col]
        info=self.obs_norm.get('zone_air_temperature_sensor',{})
        mean=float(info.get('sample_mean',295.))
        std=float(info.get('sample_std',math.sqrt(float(info.get('sample_variance',25.)))))
        measured=np.where((raw>150.)&(raw<450.),raw,raw*std+mean)
        if not np.all(np.isfinite(measured)&(measured>150.)&(measured<450.)):
            raise ValueError('invalid raw temperature invalidates diagnostic')
        self._match_readings(measured)
        actual=super().get_action(obs);expected=self.reference.get_action(obs)
        if self.diagnostic_errors:raise RuntimeError('diagnostic error invalidates identity study')
        for key in actual:
            if (actual[key].dtype!=expected[key].dtype or actual[key].shape!=expected[key].shape
                    or actual[key].tobytes()!=expected[key].tobytes()):
                raise RuntimeError('action identity mismatch')
        self.identity_checks+=1
        self.observations.append(np.array(obs,copy=True))
        self.actions.append(actual['continuous_action'].copy());self.discrete.append(actual['discrete_action'].copy())
        return actual

    def _dispatch(self,group,temp,low,high,load,mass,outside,water,max_flow,engaged):
        selected=self.pulse_selected_plans;saved=self.pulse_predicted_saved_W_steps
        plan=super()._dispatch(group,temp,low,high,load,mass,outside,water,max_flow,engaged)
        try:
            group=np.asarray(group,dtype=int);key=tuple(group.tolist())
            gain,tie=self.gain[group],self.coupling[group]
            floating=(temp+gain*(load+tie*mass))/(1.+gain*tie)
            for event in self.events:
                if tuple(event['group'])==key and self.k==event['step']+1:
                    event.update(next_run=int(plan['run']),next_pulse=self.pulse_selected_plans>selected,
                        next_proxy_W=self._power_proxy(group,plan,self._return_temperature(group,temp),outside,water),
                        next_coil_W=float(plan['coil'].sum()),next_off_miss_K=miss(floating,low,high),
                        state_forecast_error_K=(temp-event['first']).copy(),
                        coast_forecast_error_K=(floating-event['coast']).copy(),
                        target_change_K=float(max(np.max(np.abs(low-event['low'])),np.max(np.abs(high-event['high'])))),
                        load_change_W=float(np.max(np.abs(load-event['load']))),
                        gain_change_relative=float(np.max(np.abs(gain/event['gain']-1.))))
            if self.pulse_selected_plans>selected:
                first=self._predict(group,temp,mass,load,plan)
                self.events.append(dict(step=int(self.k),group=group.tolist(),
                    first=first.copy(),coast=self._coast_after_first(group,first,mass,load).copy(),
                    low=low.copy(),high=high.copy(),load=load.copy(),gain=gain.copy(),
                    noise=self.noise[group].copy(),reserve=self.MARGIN_SIGMA*self.noise[group].copy(),
                    predicted_saved_W_steps=float(self.pulse_predicted_saved_W_steps-saved),
                    first_coil_W=float(plan['coil'].sum()),first_proxy_W=self._power_proxy(
                        group,plan,self._return_temperature(group,temp),outside,water),
                    observed_water_K=float(water),off_counterfactual_observed=False))
        except Exception:
            self.diagnostic_errors+=1
        return plan


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path,data):
    def encode(x):
        if isinstance(x,np.ndarray):return x.tolist()
        if isinstance(x,np.generic):return x.item()
        raise TypeError(type(x).__name__)
    Path(path).write_text(json.dumps(data,indent=2,default=encode,allow_nan=False)+'\n')


def source_pins():
    paths=subprocess.check_output(['git','ls-files'],cwd=ROOT,text=True).splitlines()
    return {p:digest(ROOT/p) for p in paths if p.endswith(('.py','.toml','.lock'))}


def stage(out):
    import ast
    import shutil
    src=ROOT/'smart_buildings/training_scenarios'/CASE;dst=out/'staged'/CASE
    dst.mkdir(parents=True);pins={}
    for name in ('config.gin','config.yaml','floor_plan.npy','zone_map.npy'):
        path=src/name;pins[str(path.relative_to(ROOT))]=digest(path);shutil.copy2(path,dst/name)
    text=(src/'config.gin').read_text()
    for field,target in (('weather_csv_path','weather.csv'),('floor_plan_filepath','floor_plan.npy'),('zone_map_filepath','zone_map.npy')):
        pattern=rf'(?m)^(\s*{field}\s*=\s*)([\x22\x27].*[\x22\x27])\s*(?:#.*)?$'
        matches=list(re.finditer(pattern,text))
        if len(matches)!=1:raise ValueError('ambiguous input macro')
        p=(ROOT/ast.literal_eval(matches[0][2].replace('\\','/'))).resolve()
        if not p.is_relative_to(ROOT):raise ValueError('input escapes checkout')
        pins[str(p.relative_to(ROOT))]=digest(p);shutil.copy2(p,dst/target)
        text=re.sub(pattern,lambda m:m[1]+json.dumps((dst/target).as_posix()),text)
    text=re.sub(r'(?m)^(\s*metrics_path\s*=).*$',lambda m:m[1]+' '+json.dumps((dst/'metrics').as_posix()),text)
    (dst/'config.gin').write_text(text)
    return pins,{str(p.relative_to(out)):digest(p) for p in dst.rglob('*') if p.is_file()}


def child(out):
    from smart_buildings import evaluate
    instances=[]
    def factory(meta,action_spec=None):
        p=PulseRealizationPolicy(meta,action_spec);instances.append(p);return p
    old=evaluate.POLICY_MAP;started=time.monotonic();cpu=time.process_time();error=None
    try:
        evaluate.POLICY_MAP={'m29_diagnostic':factory}
        evaluate.main(['--policies','m29_diagnostic','--scenarios-dir',str(out/'staged'),
            '--buildings','building_train_2','--weathers','denver_8','--steps','2016','--results-dir',str(out/'results')])
        p=instances[0]
        if p.k!=2016 or p.identity_checks!=2016 or p.stats.get('guarded_steps',0):raise ValueError('invalid completed action/guard contract')
    except BaseException as exc:
        error=f'{type(exc).__name__}: {exc}';raise
    finally:
        if len(instances)==1:
            p=instances[0];write(out/'events.json',p.events)
            np.savez_compressed(out/'observed_transitions.npz',observations=np.asarray(p.observations),
                continuous_actions=np.asarray(p.actions),discrete_actions=np.asarray(p.discrete))
            write(out/'child.json',dict(status='COMPLETE' if error is None else 'FAILED',error=error,
                steps=p.k,identity_checks=p.identity_checks,diagnostic_errors=p.diagnostic_errors,
                guarded_steps=p.stats.get('guarded_steps',0),diagnostics=p.experiment_diagnostics(),
                wall_s=time.monotonic()-started,cpu_s=time.process_time()-cpu))


def run(out):
    import importlib.metadata
    import platform
    out=out.resolve();out.mkdir(parents=True,exist_ok=False);started=time.monotonic()
    receipt=dict(status='STARTED',scope='DIAGNOSTIC_ONLY_NO_CONTROL_COMPARISON',source_sha=
        subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        parent_source_sha='b791f870548798f07abed6174e7460bbc6446d1d',
        case=CASE,steps=2016,timeout_s=600,workers=1,threads=1,retries=0,
        runtime={'python':platform.python_version(),**{n:importlib.metadata.version(n) for n in ('numpy','numba','pandas')}})
    write(out/'receipt.json',receipt)
    try:
        if subprocess.check_output(['git','status','--porcelain','--untracked-files=no'],cwd=ROOT,text=True).strip():
            raise ValueError('commit source before run')
        source=source_pins();inputs,staged=stage(out)
        write(out/'pins.json',dict(source=source,inputs=inputs,staged=staged))
        with (out/'evaluator.log').open('x') as log:
            result=subprocess.run([sys.executable,'-B','-m','team_tools.pulse_realization','--child','--output',str(out)],
                cwd=ROOT,env={**os.environ,**THREADS,'PYTHONHASHSEED':'0','MPLBACKEND':'Agg'},
                stdout=log,stderr=subprocess.STDOUT,timeout=max(1.,600.-(time.monotonic()-started)))
        c=json.loads((out/'child.json').read_text())
        if result.returncode or c['status']!='COMPLETE':raise ValueError('child incomplete')
        if source_pins()!=source or any(digest(ROOT/p)!=h for p,h in inputs.items()) or any(digest(out/p)!=h for p,h in staged.items()):
            raise ValueError('source/input changed')
        receipt.update(status='COMPLETE',child=c,files={str(p.relative_to(out)):digest(p) for p in out.rglob('*')
            if p.is_file() and p.name!='receipt.json'})
    except BaseException as exc:
        receipt.update(status='FAILED',failure=f'{type(exc).__name__}: {exc}')
    finally:
        receipt['wall_s']=time.monotonic()-started;write(out/'receipt.json',receipt)
    print(receipt['status'],out/'receipt.json',flush=True)
    return 0 if receipt['status']=='COMPLETE' else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--child',action='store_true');a=parser.parse_args()
    if a.child:child(a.output.resolve());return 0
    return run(a.output)

if __name__=='__main__':raise SystemExit(main())
