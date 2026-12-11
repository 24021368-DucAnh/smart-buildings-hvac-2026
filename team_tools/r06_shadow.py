"""Observation-only diagnostics; frozen R04 is the sole action authority.

Codex-assisted tooling. Inherited controller provenance stays in
team/research/nmindui_20261209/PROVENANCE.json. No reward/safety guarantee.
"""
from collections import Counter
import copy
import math

import numpy as np

from team.research.nmindui_20261209.pressure_trim import (
    Team3FlowPreservingPressurePolicy as R04, trim_pressure,
)
from team.research.nmindui_20261209.guarded_rank import Team3ComponentGuardPolicy as R06
from team.research.nmindui_20261209.rank_trim import _running_pressure_after_trim


def pump_command(coil, supply, water):
    """Exact current-step formula transcription, not a physical meter."""
    coil, supply = np.asarray(coil, dtype=float), np.asarray(supply, dtype=float)
    if coil.shape != supply.shape or not coil.size:
        raise ValueError('pump arrays must have matching nonempty shapes')
    if not np.isfinite(coil).all() or not np.isfinite(supply).all() or not math.isfinite(water):
        raise ValueError('pump inputs must be finite')
    want = coil / (R06.COIL_WK * np.maximum(water-supply, 1.))
    pressure = float(np.clip(np.max(want)**2*1.03, 0., 20.)) if np.any(coil > 1.) else 0.
    return {'pressure': pressure, 'max_want': float(want.max()),
            'threshold_over_9': pressure > 9.}


def analyse_grid(policy, p, r, dampers, air, chiller, coil, miss, cost_off):
    """Mirror frozen guard for explanation; never used to produce actions."""
    arrays = (p, r, dampers, air, chiller, coil, miss)
    if not all(np.isfinite(a).all() for a in arrays) or not math.isfinite(cost_off):
        raise ValueError('grid inputs must be finite')
    fan0 = air/policy.AIR_WK*np.maximum(p, policy.PRESSURE_FLOOR)/policy.FAN_EFFICIENCY*(2.-r)
    fan1 = air/policy.AIR_WK*_running_pressure_after_trim(p, dampers, policy.PRESSURE_FLOOR)/policy.FAN_EFFICIENCY*(2.-r)
    # Preserve frozen selector's operation ordering, including float ties.
    native = (policy.ELECTRIC_WEIGHT*(fan0+chiller)+coil.sum(axis=1)
              +policy.COMFORT_W_PER_K*miss.sum(axis=1))
    post = (policy.ELECTRIC_WEIGHT*(fan1+chiller)+coil.sum(axis=1)
            +policy.COMFORT_W_PER_K*miss.sum(axis=1))
    i0, iu = int(np.argmin(native)), int(np.argmin(post))
    baseline = None if cost_off <= native[i0] else i0
    unrestricted = None if cost_off <= post[iu] else iu
    eligible = np.zeros(len(p), dtype=bool)
    strict = np.zeros(len(p), dtype=bool)
    positive = {'coil': [[] for _ in p], 'miss': [[] for _ in p]}
    reasons = []
    for i in range(len(p)):
        positive['coil'][i] = np.flatnonzero(coil[i] > coil[i0]).tolist()
        positive['miss'][i] = np.flatnonzero(miss[i] > miss[i0]).tolist()
    tie_floor = 1e-12*max(1., abs(float(post[i0])))
    if baseline is None:
        reasons = [['reference_off'] for _ in p]
    else:
        eligible = ((fan1 <= fan1[i0]) & (chiller <= chiller[i0])
                    & np.all(coil <= coil[i0], axis=1) & np.all(miss <= miss[i0], axis=1))
        strict = post < post[i0]-tie_floor
        for i in range(len(p)):
            reasons.append([name for name, bad in (
                ('fan', fan1[i] > fan1[i0]), ('chiller', chiller[i] > chiller[i0]),
                ('zone_coil', bool(positive['coil'][i])), ('zone_miss', bool(positive['miss'][i])),
                ('not_strict_proxy_improvement', not strict[i]),
            ) if bad])
    improving = eligible & strict
    selected = (int(np.argmin(np.where(improving, post, np.inf)))
                if improving.any() else baseline)
    return {'baseline': baseline, 'native_index': i0, 'unrestricted': unrestricted,
            'selected': selected, 'eligible': eligible, 'strict': strict,
            'reasons': reasons, 'positive_zones': positive, 'fan': fan1,
            'native_cost': native, 'post_cost': post, 'tie_floor': tie_floor,
            'chiller': chiller, 'coil': coil, 'miss': miss, 'dampers': dampers,
            'p': p, 'r': r, 'cost_off': float(cost_off)}


class _Probe(R06):
    def _rank_candidates(self, *args):
        winner = super()._rank_candidates(*args)
        self.report = analyse_grid(self, *args)
        if winner != self.report['selected']:
            raise ValueError('shadow explanation differs from frozen R06 selector')
        return winner


def probe_dispatch(owner, args, baseline, top_k):
    """Disposable copied fields: no shadow writes can reach R04 arrays/counters."""
    probe = _Probe.__new__(_Probe)
    for name in ('gain', 'coupling', 'last_flow', 'grid_p', 'grid_s', 'grid_r'):
        value = np.array(getattr(owner, name), copy=True)
        value.flags.writeable = False
        setattr(probe, name, value)
    probe.pressure_trim_enabled = probe.ranking_trim_enabled = True
    for name in (*R06.GUARD_KEYS, 'rank_evaluations', 'rank_changed', 'off_to_on',
                 'on_plans', 'eligible_plans', 'trimmed_plans', 'modeled_fan_Wh_before',
                 'modeled_fan_Wh_after', 'max_flow_relative_error'):
        setattr(probe, name, 0)
    probe.report = None
    copied = tuple(np.array(a, copy=True) if isinstance(a, np.ndarray) else a for a in args)
    probe._dispatch(*copied)  # actual frozen R06 dispatcher; its result is discarded
    group, temp, low, high, load, mass, outside, _, max_flow, engaged = copied
    report = probe.report
    if report is None:
        pull = load+probe.coupling[group]*mass
        floating = (temp+probe.gain[group]*pull)/(1.+probe.gain[group]*probe.coupling[group])
        miss_off = np.maximum(low-floating, 0.)+np.maximum(floating-high, 0.)
        if engaged and probe.COMFORT_W_PER_K*float(miss_off.sum()) > 0.:
            raise ValueError('missing shadow grid report on ranked dispatch, including OFF')
        if baseline['run']:
            raise ValueError('R04 is ON but shadow skipped ranking')
        return None, []
    bi = report['baseline']
    if (bi is not None) != bool(baseline['run']):
        raise ValueError('shadow native ON/OFF differs from actual R04')
    weights = probe.last_flow[group]
    back = float(np.sum(weights*temp)/max(np.sum(weights), 1e-9))
    supplies = np.minimum(probe.grid_s, probe.grid_r*back+(1.-probe.grid_r)*outside)
    if bi is not None:
        pressure, damper = trim_pressure(float(probe.grid_p[bi]), report['dampers'][bi],
                                         floor_pa=probe.PRESSURE_FLOOR)
        checks = ((pressure, baseline['pressure']), (damper, baseline['damper']),
                  (probe.grid_s[bi], baseline['setpoint']), (probe.grid_r[bi], baseline['recirc']),
                  (report['coil'][bi], baseline['coil']), (supplies[bi], baseline['supply']),
                  (report['miss'][bi].sum(), baseline['miss']))
        if not all(np.allclose(a, b, rtol=1e-12, atol=1e-12) for a, b in checks):
            raise ValueError('shadow native reference does not bind actual R04 plan')
    indices = {i for i in (bi, report['unrestricted'], report['selected']) if i is not None}
    order = np.argsort(report['post_cost'], kind='stable')
    stable_ranks = np.empty(len(order), dtype=int)
    stable_ranks[order] = np.arange(len(order))
    indices.add(report['native_index'])
    indices.update(map(int, order[:top_k]))
    rows = []
    i0 = report['native_index']
    for i in sorted(indices):
        rows.append({
            'index': i, 'grid_pressure': float(probe.grid_p[i]),
            'post_trim_pressure': float(_running_pressure_after_trim(probe.grid_p,
                                        report['dampers'], probe.PRESSURE_FLOOR)[i]),
            'grid_setpoint': float(probe.grid_s[i]), 'supply_kelvin': float(supplies[i]),
            'recirc': float(probe.grid_r[i]), 'post_fan_proxy': float(report['fan'][i]),
            'chiller_proxy': float(report['chiller'][i]), 'coil_proxy_by_zone': report['coil'][i].tolist(),
            'miss_kelvin_by_zone': report['miss'][i].tolist(), 'post_cost_proxy': float(report['post_cost'][i]),
            'native_cost_proxy': float(report['native_cost'][i]),
            'stable_post_cost_rank_zero_based': int(stable_ranks[i]),
            'in_top_k_post_cost': bool(stable_ranks[i] < top_k),
            'delta_vs_reference_post_proxy': float(report['post_cost'][i]-(
                report['cost_off'] if bi is None else report['post_cost'][i0])),
            'delta_post_cost_proxy': float(report['post_cost'][i]-report['post_cost'][i0]) if bi is not None else None,
            'delta_fan_proxy': float(report['fan'][i]-report['fan'][i0]) if bi is not None else None,
            'delta_chiller_proxy': float(report['chiller'][i]-report['chiller'][i0]) if bi is not None else None,
            'max_zone_coil_increase': float(np.max(report['coil'][i]-report['coil'][i0])) if bi is not None else None,
            'max_zone_miss_increase': float(np.max(report['miss'][i]-report['miss'][i0])) if bi is not None else None,
            'coil_increase_local_zones': report['positive_zones']['coil'][i] if bi is not None else [],
            'miss_increase_local_zones': report['positive_zones']['miss'][i] if bi is not None else [],
            'reasons': report['reasons'][i], 'eligible': bool(report['eligible'][i]),
            'strict_proxy_improvement': bool(report['strict'][i]),
        })
    return report, rows


class ShadowCollector:
    def __init__(self, max_samples=200, top_k=3):
        self.max_samples, self.top_k = max_samples, top_k
        self.counts, self.rejection_reasons, self.rejection_overlaps = Counter(), Counter(), Counter()
        self.improving_row_reasons = Counter()
        self.examples, self.errors, self.pending = [], [], []
        self.error_count = self.samples_dropped = self.action_checks = self.identity_mismatches = 0

    def error(self, reason):
        self.error_count += 1
        if len(self.errors) < 20:
            self.errors.append(str(reason))

    def record_grid(self, report):
        self.counts['rank_evaluations'] += 1
        b, u, s = (report[k] for k in ('baseline', 'unrestricted', 'selected'))
        self.counts['native_off'] += int(b is None)
        self.counts['unrestricted_changes'] += int(u != b)
        self.counts['r06_changes'] += int(s != b)
        self.counts['weak_eligible_extra_rows'] += int(report['eligible'].sum())-int(b is not None)
        self.counts['strict_improving_rows'] += int(report['strict'].sum())
        self.counts['strict_eligible_rows'] += int((report['eligible'] & report['strict']).sum())
        if u != b:
            reasons = report['reasons'][u] if u is not None else ['unrestricted_off']
            self.counts['unrestricted_rejected'] += int(bool(reasons))
            if reasons:
                self.rejection_reasons.update(reasons)
                self.rejection_overlaps['+'.join(sorted(reasons))] += 1
        for i in np.flatnonzero(report['strict']):
            self.improving_row_reasons.update(report['reasons'][int(i)])

    def save_example(self, example):
        if len(self.examples) < self.max_samples:
            self.examples.append(example)
        else:
            self.samples_dropped += 1

    def capture(self, owner, args, plan):
        group = args[0].copy()
        item = {'group': group, 'plan': {k: copy.deepcopy(plan[k]) for k in ('coil', 'supply', 'run', 'miss')},
                'water': float(args[7]), 'report': None, 'rows': []}
        self.pending.append(item)
        report, rows = probe_dispatch(owner, args, plan, self.top_k)
        item.update(report=report, rows=rows)
        if report is None:
            self.counts['dispatch_without_grid'] += 1
        else:
            self.record_grid(report)

    def finish_step(self, owner):
        expected = [tuple(g.tolist()) for g in owner.members if g.size]
        observed = [tuple(item['group'].tolist()) for item in self.pending]
        if observed != expected or not self.pending:
            raise ValueError('incomplete AHU plans for global pump composition')
        water = self.pending[0]['water']
        if any(item['water'] != water for item in self.pending):
            raise ValueError('inconsistent common water temperature')
        coil, supply = np.zeros(owner.nz), np.full(owner.nz, 290.)
        for item in self.pending:
            coil[item['group']], supply[item['group']] = item['plan']['coil'], item['plan']['supply']
        base_pump = pump_command(coil, supply, water)
        for item in self.pending:
            report, group = item['report'], item['group']
            if report is None:
                continue
            informative = (report['unrestricted'] != report['baseline'] or report['selected'] != report['baseline'])
            for row in item['rows']:
                new_coil, new_supply = coil.copy(), supply.copy()
                new_coil[group] = row['coil_proxy_by_zone']
                new_supply[group] = row['supply_kelvin']
                candidate = pump_command(new_coil, new_supply, water)
                row['global_pump_formula'] = candidate
                row['delta_global_pump_pressure'] = candidate['pressure']-base_pump['pressure']
                row['new_threshold_over_9'] = candidate['threshold_over_9'] and not base_pump['threshold_over_9']
                for label, key in (('unrestricted', 'unrestricted'), ('r06_selected', 'selected')):
                    if row['index'] == report[key] and report[key] != report['baseline']:
                        self.counts[label+'_global_pump_increase'] += int(row['delta_global_pump_pressure'] > 0.)
                        self.counts[label+'_new_threshold_over_9'] += int(row['new_threshold_over_9'])
            if informative:
                self.save_example({'step': int(owner.k)-1, 'global_zone_indices': group.tolist(),
                    'water_kelvin': water, 'water_slot_present': bool(owner.water_slot),
                    'baseline_index': report['baseline'], 'unrestricted_index': report['unrestricted'],
                    'r06_selected_index': report['selected'], 'tie_floor': report['tie_floor'],
                    'off_option': {'cost_proxy': report['cost_off'],
                                   'miss_sum_kelvin': report['cost_off']/owner.COMFORT_W_PER_K},
                    'reference': {'run': item['plan']['run'], 'miss_sum_kelvin': item['plan']['miss'],
                        'native_cost_proxy': report['cost_off'] if report['baseline'] is None
                            else float(report['native_cost'][report['baseline']]),
                        'post_cost_proxy': report['cost_off'] if report['baseline'] is None
                            else float(report['post_cost'][report['baseline']])},
                    'baseline_global_pump_formula': base_pump, 'rows': item['rows'],
                    'composition': 'one AHU substituted, all other AHUs held at actual R04 plans'})
        self.counts['complete_steps'] += 1
        self.pending = []

    def receipt(self, expected_steps):
        complete = self.action_checks == self.counts['complete_steps'] == expected_steps
        status = ('FAILED_DIAGNOSTICS' if self.error_count or self.identity_mismatches else
                  'DIAGNOSTIC_COMPLETE' if complete else 'INCOMPLETE')
        return {'schema': 'r06-shadow-case-v1', 'status': status, 'action_authority': R04.name,
                'expected_steps': expected_steps, 'exact_action_checks': self.action_checks,
                'identity_mismatches': self.identity_mismatches, 'counts': dict(self.counts),
                'unrestricted_rejection_reasons_overlapping': dict(self.rejection_reasons),
                'unrestricted_rejection_combinations': dict(self.rejection_overlaps),
                'strict_improving_grid_row_reasons_overlapping': dict(self.improving_row_reasons),
                'samples_saved': len(self.examples), 'samples_dropped': self.samples_dropped,
                'sampling': 'first N informative decisions; aggregates continue over all decisions',
                'error_count': self.error_count, 'errors_first_20': self.errors,
                'limitations': ['Diagnosis only; no gain/leaderboard conclusion.',
                    'Same-state formula counterfactual; not a meter, actual boost or trajectory.',
                    'Every alternative substitutes one AHU only, not simultaneous optimization.']}


class _ObservedR04(R04):
    def __init__(self, metadata, action_spec, collector):
        self.shadow = collector
        super().__init__(metadata, action_spec)

    def _dispatch(self, *args):
        plan = super()._dispatch(*args)  # the authoritative, frozen R04 implementation
        try:
            self.shadow.capture(self, args, plan)
        except Exception as exc:
            self.shadow.error(type(exc).__name__+': '+str(exc))
        return plan  # never return the probe plan

    def _decide(self, obs):
        self.shadow.pending = []
        action = super()._decide(obs)
        try:
            self.shadow.finish_step(self)
        except Exception as exc:
            self.shadow.error(type(exc).__name__+': '+str(exc))
        return action


class R04ShadowPolicy:
    name = 'team3_r04_r06_shadow_diagnostic'

    def __init__(self, building_meta_data, action_spec=None, *, max_samples=200, top_k=3):
        self.collector = ShadowCollector(max_samples, top_k)
        self.policy = _ObservedR04(copy.deepcopy(building_meta_data), action_spec, self.collector)
        self.reference = R04(copy.deepcopy(building_meta_data), action_spec)

    def reset(self):
        self.collector.__init__(self.collector.max_samples, self.collector.top_k)
        self.policy.reset()
        self.reference.reset()

    def get_action(self, obs):
        actual = self.policy.get_action(np.array(obs, copy=True))
        expected = self.reference.get_action(np.array(obs, copy=True))
        equal = actual.keys() == expected.keys() and all(
            np.asarray(actual[k]).dtype == np.asarray(expected[k]).dtype
            and np.array_equal(actual[k], expected[k]) for k in actual)
        if not equal:
            self.collector.identity_mismatches += 1
            raise RuntimeError('R04 action identity mismatch; diagnostic aborted')
        self.collector.action_checks += 1
        if self.policy.stats.get('guarded_steps', 0) or self.reference.stats.get('guarded_steps', 0):
            self.collector.error('frozen R04 fallback observed; diagnostics invalid')
        return actual
