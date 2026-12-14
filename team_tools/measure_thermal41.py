"""Paired local study, not a B02 release audit. Uses the official step, validation and tracker."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, time

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT/'artifacts'/'thermal41'
HERE.mkdir(parents=True,exist_ok=True)
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)
for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS',
          'NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[k] = '1'
os.environ.update(MPLBACKEND='Agg', MPLCONFIGDIR=str(HERE/'cache'/'mpl'), NUMBA_CACHE_DIR=str(HERE/'cache'/'numba'))
from smart_buildings import evaluate as ev
from team_tools.run_nmindui_pressure import ROSTER

from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy
import numpy as np

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(tag, arm, index, steps):
    from team.research.nmindui_20261209.conformal_thermal_mpc import (
        Team3ConformalThermalMPCPolicy, Team3ConformalThermalPhysicsPolicy, Team3HeatedReleasePolicy)
    from team.research.nmindui_20261209.trust_decision import Team3TrustPolicy
    from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
    policies={'R04':Team3FlowPreservingPressurePolicy, 'R42':Team3TrustPolicy,
              'R41':Team3ConformalThermalMPCPolicy, 'PHYS':Team3ConformalThermalPhysicsPolicy,
              'M50':Team3HeatedReleasePolicy, 'M46':Team3RecoveryPolicy}
    assert tag.isidentifier() and arm in policies and 0<=index<len(ROSTER) and steps in (288,8640)
    if not __debug__:
        raise RuntimeError('measurement requires assertions enabled')
    base=policies[arm]
    folder=HERE/'runs'/tag/(arm+'-'+str(index))
    folder.mkdir(parents=True,exist_ok=False)
    source=ROOT/'smart_buildings/training_scenarios'/ROSTER[index]
    def pins():
        paths=[source/f for f in ('config.gin','config.yaml','floor_plan.npy','zone_map.npy')]
        paths += [ROOT/spec['path'] for spec in json.loads(
            (ROOT/'evidence/M50.manifest.json').read_bytes())['sources']]
        paths += [ROOT/'team/research/nmindui_20261209'/f for f in
                  ('conformal_thermal_mpc.py','trust_decision.py')]
        paths += [ROOT/'uv.lock', ROOT/'team_tools/batch_thermal41.py']
        paths+=[ROOT/'smart_buildings/evaluate.py',ROOT/'configs/benchmark_manifest.yaml',Path(__file__)]

        return {str(p.relative_to(ROOT)):digest(p) for p in sorted(paths)}
    pre=pins()
    revision=subprocess.check_output(['git','rev-parse','HEAD']).decode().strip()
    assert not subprocess.check_output(['git','--no-optional-locks','status','--porcelain'])
    actions=hashlib.sha256()
    events=[]
    persistence=[]

    class Watched(base):
        def event_counts(self):
            return tuple(getattr(self, key, 0) for key in (
                'deferred', 'split_calls', 'precool_deferred', 'coast_closed_ahus'))

        def get_action(self,obs):
            old = self.event_counts()
            previous=self.seen
            a=super().get_action(obs)
            assert not self.stats.get('guarded_steps',0)
            for key in ('continuous_action','discrete_action'):
                arr=a[key]
                assert np.isfinite(arr).all()
                actions.update(arr.tobytes())
            if arm in ('R41','R42') and self.learner.transitions>self.learner.SCORE_WARMUP:
                diff=self.seen-previous
                persistence.append((diff.size,np.abs(diff).sum(), np.square(diff).sum()))
            np_flags = self.event_counts()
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
    policy=Watched(meta,env.action_spec())
    result=ev.run_policy(env,tracker,policy,steps)
    assert len(events)==policy.k==result['num_steps']==steps
    info=ev.save_data(tracker,folder,arm)
    assert info['total_steps']==steps and pre==pins()
    info['num_ahus']=len(meta['ahu_zone_assignments'])
    assert np.isfinite(info['total_reward'])
    (folder/arm/'summary.json').write_text(json.dumps(info,allow_nan=False,indent=2))
    np.savetxt(folder/'events.csv',events,fmt='%d',delimiter=',',header='deferrals,splits,precool,coast,ahu_on')
    counters=policy.experiment_diagnostics()
    counters.setdefault('occupancy_guarded_steps',0)
    if arm in ('R41','R42'):
        n,sa,ss=np.sum(persistence,axis=0)
        assert counters['ml_invalid_steps']==0 and n==counters['ml_scored_zone_steps']>0
        counters.update(ml_mae_hold_K=sa/n,ml_rmse_hold_K=np.sqrt(ss/n))
    metrics=dict(loss=-info['total_reward']/steps,diagnostics=counters)
    for k,weight,total,sgn in [('comfort','productivity_weight','total_normalized_productivity_regret',-1),
                             ('cost','energy_weight','total_normalized_energy_cost',1),
                             ('carbon','carbon_weight','total_normalized_carbon_emission',1)]:
        metrics['weighted_'+k+'_loss']=sgn*info[weight]*info[total]/steps
    assert abs(metrics['loss']-sum(metrics['weighted_'+k+'_loss'] for k in ('comfort','cost','carbon')))<1e-8
    record=dict(revision=revision,arm=arm,case=ROSTER[index],steps=steps,source=pre,wall=time.monotonic()-start,
                metrics=metrics,action_hash=actions.hexdigest(),logs={str(q.relative_to(folder)):digest(q) for q in folder.rglob('*') if q.is_file()})
    (folder/'result.json').write_text(json.dumps(record,indent=2,default=lambda v:v.item(),allow_nan=False))
    print('DONE',arm,index,metrics['loss'],counters.get('precool_deferred_ahu_steps'),counters.get('coast_closed_ahus'),flush=True)

if __name__=='__main__':
    run(sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]))
