"""Paired local study, not a B02 release audit. Uses the official step, validation and tracker."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT/'artifacts'/'hourly'
HERE.mkdir(parents=True,exist_ok=True)
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS',
          'NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[k] = '1'
os.environ.update(MPLBACKEND='Agg', MPLCONFIGDIR=str(HERE/'cache'/'mpl'), NUMBA_CACHE_DIR=str(HERE/'cache'/'numba'))
from smart_buildings import evaluate as ev
from team_tools.run_nmindui_pressure import ROSTER
ROSTER=ROSTER+("building_train_8/fairbanks_8","building_train_8/denver_6")
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy
import numpy as np

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(tag, arm, index, steps):
    from team.research.nmindui_20261209.heat_forecast import Team3HeatForecastPolicy
    assert tag.isidentifier() and arm in ('M46','R38','HOLD') and 0<=index<7 and steps in (288,8640)
    base=Team3RecoveryPolicy if arm=='M46' else Team3HeatForecastPolicy
    folder=HERE/'runs'/tag/(arm+'-'+str(index))
    folder.mkdir(parents=True,exist_ok=False)
    source=ROOT/'smart_buildings/training_scenarios'/ROSTER[index]
    def pins():
        paths=[source/f for f in ('config.gin','config.yaml','floor_plan.npy','zone_map.npy')]
        paths+=list((ROOT/'team/research/nmindui_20261209').glob('*.py'))
        paths+=[ROOT/'smart_buildings/evaluate.py',ROOT/'configs/benchmark_manifest.yaml',Path(__file__)]

        return {str(p.relative_to(ROOT)):digest(p) for p in sorted(paths)}
    pre=pins()
    revision=subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()
    assert not subprocess.check_output(['git','--no-optional-locks','status','--porcelain'])
    actions=hashlib.sha256()
    events=[]

    class Watched(base):
        def get_action(self,obs):
            old=(self.start_checks,self.deferred,self.split_calls)
            hour,_=self._clock(obs)
            a=super().get_action(obs)
            assert not self.stats.get('guarded_steps',0)
            for key in ('continuous_action','discrete_action'):
                arr=a[key]
                assert np.isfinite(arr).all()
                actions.update(arr.tobytes())
            np_flags=(self.start_checks,self.deferred,self.split_calls)
            events.append((*[b-a for a,b in zip(old,np_flags)],int(a['discrete_action'][:self.na].sum())))
            if self.k%720==0:
                print('STEPS',self.k,arm,index,flush=True)
            return a
    start=time.monotonic()
    env=ev.load_hybrid_environment(source/'config.gin')
    tracker=ev.SimulationTracker(env,vmin=280,vmax=310,capture_snapshots=False)
    env.metrics_path=None
    env._occupancy_normalization_constant=125.0
    meta=ev.create_building_meta_data(env,source)
    policy=Watched(meta,env.action_spec(),**({'method':'hold'} if arm=='HOLD' else {}))
    result=ev.run_policy(env,tracker,policy,steps)
    assert len(events)==policy.k==result['num_steps']==steps
    if arm!='M46':
        np.savetxt(folder/'pred.csv', policy.predictor.scores,delimiter=',',header='tick,ridge,hold,y')
    info=ev.save_data(tracker,folder,arm)
    assert info['total_steps']==steps and pre==pins()
    info['num_ahus']=len(meta['ahu_zone_assignments'])
    assert np.isfinite(info['total_reward'])
    (folder/arm/'summary.json').write_text(json.dumps(info,allow_nan=False,indent=2))
    np.savetxt(folder/'events.csv',events,fmt='%d',delimiter=',',header='checks,deferrals,splits,ahu_on')
    counters=policy.experiment_diagnostics()
    counters.setdefault('occupancy_guarded_steps',0)
    metrics=dict(loss=-info['total_reward']/steps,diagnostics=counters)
    for k,weight,total,sgn in [('comfort','productivity_weight','total_normalized_productivity_regret',-1),
                             ('cost','energy_weight','total_normalized_energy_cost',1),
                             ('carbon','carbon_weight','total_normalized_carbon_emission',1)]:
        metrics['weighted_'+k+'_loss']=sgn*info[weight]*info[total]/steps
    assert abs(metrics['loss']-sum(metrics['weighted_'+k+'_loss'] for k in ('comfort','cost','carbon')))<1e-8
    record=dict(revision=revision,arm=arm,case=ROSTER[index],steps=steps,source=pre,wall=time.monotonic()-start,
                metrics=metrics,action_hash=actions.hexdigest(),logs={str(q.relative_to(folder)):digest(q) for q in folder.rglob('*') if q.is_file()})
    (folder/'result.json').write_text(json.dumps(record,indent=2,default=lambda v:v.item(),allow_nan=False))
    print('DONE',arm,index,metrics['loss'],counters.get('closing_steps'),flush=True)

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
