"""R40 targeted ablation on the designated threshold case. AI-assisted."""
import argparse
import hashlib
import json
import subprocess

from team_tools.capture_heat import BASE, ORDER, ROOT
from team_tools.audit_hourly import METRICS
from team_tools.measurements import check, compare, digest, read, series
from team_tools.residual_heat import HeatExperts, ResidualHeat
from team.research.nmindui_20261209.heat_forecast import HeatForecaster, Team3HeatForecastPolicy
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy

import numpy as np

INDEX = 25
CASE = ORDER[INDEX]
ARMS = ('M46', 'HOLD', 'R38', 'R40')
OUT = BASE.parent/'boundary'
check(CASE == 'building_train_7/fairbanks_7', 'roster changed')


class ContextualForecast(HeatForecaster):
    """Use the R38 clock, label and warm-up, then expose the R40 vote."""

    def __init__(self):
        super().__init__()
        self.residual = ResidualHeat()
        self.mix = HeatExperts()

    def observe(self, tick, share, kw, cold, people):
        self.residual.step(tick, share, kw, cold)
        correction = self.residual.history[-1][-1] if tick is not None else 0.
        prediction = self.mix.step(tick, share, correction)
        pair = super().observe(tick, share, kw, cold, people)
        if pair is None:
            return None
        value = float(prediction[1])
        self.scores[-1] = (tick, value, pair[1], self.scores[-1][-1])
        return value, pair[1]


class ExpertPolicy(Team3HeatForecastPolicy):
    name = 'team3_hourly_experts_r40'

    def reset(self):
        super().reset()
        self.predictor = ContextualForecast()


def pins():
    original = read(BASE/f'M46-{INDEX}/result.json')
    check(original['case'] == CASE, 'case')
    files = {**original['source'], 'team_tools/heat_trial.py':digest(ROOT/'team_tools/heat_trial.py')}
    check(all(digest(ROOT/f) == h for f,h in files.items()), 'source or input')
    return files


def run(arm):
    from smart_buildings import evaluate as ev
    before = pins()
    rev = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
    check(not subprocess.check_output(['git','status','--porcelain'], cwd=ROOT), 'dirty tree')
    folder = OUT/arm
    folder.mkdir(parents=True, exist_ok=False)
    src = ROOT/'smart_buildings/training_scenarios'/CASE
    env = ev.load_hybrid_environment(src/'config.gin')
    tracker = ev.SimulationTracker(env, vmin=280, vmax=310, capture_snapshots=False)
    env.metrics_path = None
    env._occupancy_normalization_constant = 125.0
    meta = ev.create_building_meta_data(env, src)
    policy = {'M46': Team3RecoveryPolicy, 'HOLD': Team3HeatForecastPolicy,
              'R38': Team3HeatForecastPolicy, 'R40': ExpertPolicy}[arm]
    actions = hashlib.sha256()

    class Observed(policy):
        def get_action(self, obs):
            action = super().get_action(obs)
            check(not self.stats.get('guarded_steps'), 'fallback')
            for field in ('continuous_action','discrete_action'):
                check(np.isfinite(action[field]).all(), 'nonfinite action')
                actions.update(action[field].tobytes())
            return action

    controller = Observed(meta, env.action_spec(), **({'method':'hold'} if arm=='HOLD' else {}))
    r = ev.run_policy(env, tracker, controller, 8640)
    summary = ev.save_data(tracker, OUT, arm)
    check(controller.k == r['num_steps'] == summary['total_steps'] == 8640 and before == pins(), 'run')
    summary['num_ahus'] = len(meta['ahu_zone_assignments'])
    path = folder/'summary.json'
    path.write_text(json.dumps(summary, allow_nan=False))
    vals = [-r['total_reward'],
            -summary['productivity_weight']*summary['total_normalized_productivity_regret'],
            summary['energy_weight']*summary['total_normalized_energy_cost'],
            summary['carbon_weight']*summary['total_normalized_carbon_emission']]
    metrics = dict(zip(METRICS, [x/8640 for x in vals], strict=True))
    diag = controller.experiment_diagnostics()
    metrics['diagnostics'] = {'occupancy_ahu_on_steps':diag['occupancy_ahu_on_steps']}
    series(path, metrics)
    record = dict(arm=arm, case=CASE, revision=rev, inputs=before, metrics=metrics,
                  steps=controller.k, guarded=controller.stats.get('guarded_steps',0),
                  actions=actions.hexdigest(), closes=diag.get('closing_steps',0),
                  votes=diag.get('votes',[]), logs={p.name:digest(p) for p in folder.iterdir() if p.is_file()})
    (folder/'run.json').write_text(json.dumps(record, allow_nan=False))
    print(arm, metrics, record['closes'], flush=True)


def audit():
    arms, rows = {}, {}
    for arm in ARMS:
        d = OUT/arm
        r = read(d/'run.json')
        check(r['steps']==8640 and not r['guarded'] and r['arm']==arm and r['case']==CASE, 'run')
        check(r.pop('inputs') == pins() and all(digest(d/f)==h for f,h in r['logs'].items()), 'hash')
        rows[arm], _ = series(d/'summary.json', r['metrics'])
        compare(rows['M46'], rows[arm])
        arms[arm] = r
    check(arms['M46']['actions'] == read(BASE/f'M46-{INDEX}/result.json')['action_hash'], 'baseline')
    differences = {}
    for other in ARMS[:-1]:
        delta = {k:arms['R40']['metrics'][k]-arms[other]['metrics'][k] for k in METRICS}
        delta['within_limits'] = delta['loss'] <= 1e-7 and delta['weighted_comfort_loss'] <= 1e-6
        delta['changed_ahu_counts'] = [ts.isoformat() for ts,(_,v) in rows['R40'].items()
                                        if v['ahu_on'] != rows[other][ts][1]['ahu_on']]
        differences[other] = delta
    return dict(case=CASE, occupied=sum(c[0]>0 for c,_ in rows['M46'].values()),
                arms=arms, R40_minus=differences)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=(*ARMS,'audit'))
    args = p.parse_args()
    if args.action == 'audit':
        print(json.dumps(audit(), indent=2, allow_nan=False))
    else:
        run(args.action)
