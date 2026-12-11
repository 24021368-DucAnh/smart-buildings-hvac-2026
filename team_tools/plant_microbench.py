"""Synthetic plant-only experiments, NOT a building policy or competition score.

Official components are used unchanged. Fixed heat requests remove AHU/zone
feedback deliberately. Common terminal recharge prevents free initial storage.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import time

import numpy as np

from smart_buildings.smart_control.simulator import boiler, hot_water_system, pump
from smart_buildings.smart_control.utils import constants
from team.research.nmindui_20261209.nmindui_original import HeatBalanceDispatchPolicy

DT = 300.
CAPACITY = constants.WATER_HEAT_CAPACITY * constants.WATER_DENSITY * 1.5
STRATEGIES = ('threshold04', 'constant332', 'constant350', 'steady_frontier')
ROOT = Path(__file__).resolve().parents[1]


def _inputs(q, s, water):
    q, s = np.asarray(q, dtype=float), np.asarray(s, dtype=float)
    if (q.ndim != 1 or not q.size or q.shape != s.shape
            or not np.isfinite(q).all() or not np.isfinite(s).all()
            or np.any(q < 0) or not math.isfinite(water) or water <= 0
            or np.any(s <= 0)):
        raise ValueError('finite matching nonnegative heat and positive Kelvin arrays required')
    return q, s


def loop_state(q, s, water):
    """Apply frozen R04 pressure/valves to exogenous coils, using official pump.

    Feasibility is hydraulic only: no room air flow or discharge-limit model.
    Every request in the built-in experiments is either zero or well above1W.
    """
    q, s = _inputs(q, s, water)
    coefficient = HeatBalanceDispatchPolicy.COIL_WK
    want = q / (coefficient * np.maximum(water - s, 1.))
    pressure = float(np.clip(1.03 * np.max(want)**2, 0., 20.)) if np.any(q > 1.) else 0.
    valves = np.clip(want / math.sqrt(pressure), 0., 1.) if pressure > 0 else np.zeros_like(q)
    p = pump.WaterPump(1., .98, device_id='micro_pump')
    hws = hot_water_system.HotWaterSystem(
        boiler.Boiler(332., heating_rate=.5, device_id='micro_boiler'), p,
        device_id='micro_hws', header_resistance=0.)
    # HotWaterSystem.__init__ resets its pump; apply the command afterwards.
    p.differential_pressure_setpoint = pressure
    for valve in valves:
        hws.add_demand(float(.108 * valve))
    delivered = coefficient * math.sqrt(pressure) * valves * np.maximum(water - s, 0.)
    deficit = float(np.maximum(q - delivered, 0.).sum())
    return {'pressure_bar': pressure, 'pump_w': float(hws.compute_pump_power()),
            'flow_m3_s': float(hws.total_flow_rate), 'delivered_w': delivered.tolist(),
            'deficit_w': deficit, 'feasible': bool(np.allclose(delivered, q, rtol=1e-10, atol=1e-7))}


def frontier(q, s, ambient, ratio):
    """Equilibrium gas-equivalent watts; no storage/forecast/comfort term."""
    _inputs(q, s, 332.)
    if not math.isfinite(ratio) or ratio <= 0 or not math.isfinite(ambient) or ambient <= 0:
        raise ValueError('positive finite ratio and ambient required')
    b = boiler.Boiler(332., heating_rate=.5, device_id='frontier_boiler')
    rows = []
    for water in range(310, 351):
        state = loop_state(q, s, float(water))
        if state['feasible']:
            loss = float(b.compute_thermal_dissipation_rate(float(water), ambient))
            rows.append({**state, 'water_k': float(water), 'standing_loss_w': loss,
                         'equivalent_w': float(np.sum(q)) + loss + ratio * state['pump_w']})
    return rows


def rollout(profile, strategy, *, ambient=270., ratio=1.9):
    """Run published tank model with controlled exogenous heat, plus16recharge steps.

    threshold04 reproduces ONLY baseline water scheduling on these artificial
    requests; it is not the R04 building controller or a replay of its actions.
    steady_frontier uses current load only, and has no terminal/future knowledge.
    """
    if strategy not in STRATEGIES or not profile:
        raise ValueError('known strategy and nonempty profile required')
    if not math.isfinite(ambient) or ambient <= 0 or not math.isfinite(ratio) or ratio <= 0:
        raise ValueError('positive finite ambient and ratio required')
    q0, s0 = _inputs(*profile[0], 332.)
    b = boiler.Boiler(332., heating_rate=.5, device_id='rollout_boiler')
    initial = float(b.supply_water_temperature_sensor)
    heat_clock, boost_until = 10**6, -1  # frozen HeatBalanceDispatchPolicy.reset
    totals = dict(gas_j=0., pump_j=0., standing_loss_j=0.,
                  requested_heat_j=0., delivered_heat_j=0., deficit_j=0.)
    peaks, switches, previous, choices = [], 0, None, {}
    inputs = list(profile) + [(np.zeros_like(q0), s0.copy()) for _ in range(16)]
    for k, (q, s) in enumerate(inputs):
        q, s = _inputs(q, s, 332.)
        if q.shape != q0.shape:
            raise ValueError('profile zone dimensions changed')
        water = float(b.supply_water_temperature_sensor)
        state = loop_state(q, s, water)
        heat_clock = 0 if state['pressure_bar'] > 0 else heat_clock + 1
        if state['pressure_bar'] > 9.:
            boost_until = k + 36
        if k >= len(profile):
            target = 350.
        elif strategy == 'threshold04':
            target = (350. if k < boost_until else 332.) if heat_clock < 24 else 310.
        elif strategy.startswith('constant'):
            target = float(strategy[-3:])
        else:
            key = (tuple(q), tuple(s))
            if key not in choices:
                rows = frontier(q, s, ambient, ratio)
                # A target cannot fix a physically impossible request this step.
                choices[key] = min(rows, key=lambda row: row['equivalent_w'])['water_k'] if rows else 350.
            target = choices[key]
        switches += int(previous is not None and target != previous)
        previous = target
        loss = float(b.compute_thermal_dissipation_rate(water, ambient))
        draw = float(sum(state['delivered_w']))
        b.supply_water_temperature_setpoint = target
        b.apply_heat_draw(draw, ambient, DT)
        totals['gas_j'] += float(b.compute_thermal_energy_rate(0., ambient, 0.)) * DT
        totals['pump_j'] += state['pump_w'] * DT
        totals['standing_loss_j'] += loss * DT
        totals['requested_heat_j'] += float(q.sum()) * DT
        totals['delivered_heat_j'] += draw * DT
        totals['deficit_j'] += state['deficit_w'] * DT
        peaks.append(state['pressure_bar'])
    final = float(b.supply_water_temperature_sensor)
    storage = CAPACITY * (final - initial)
    residual = totals['gas_j'] - totals['delivered_heat_j'] - totals['standing_loss_j'] - storage
    comparable = totals['deficit_j'] <= 1e-5 and abs(final - 350.) < 1e-8
    return {**totals, 'strategy': strategy, 'profile_steps': len(profile), 'terminal_steps': 16,
            'initial_water_k': initial, 'final_water_k': final, 'storage_change_j': storage,
            'energy_residual_j': residual, 'comparable': comparable, 'setpoint_switches': switches,
            'max_pressure_bar': max(peaks), 'equivalent_j': totals['gas_j'] + ratio * totals['pump_j'],
            'storage_corrected_gas_j': totals['gas_j'] - storage}


def experiment():
    """Prespecified stress cases, not sampled/tuned from validation or holdout."""
    supply = np.full(8, 294.)
    profiles = {}
    for name in ('idle', 'steady_high', 'workday', 'mixed_load'):
        rows = []
        for k in range(288):
            hour = k / 12.
            q = (16000. if name == 'steady_high' else
                 8000. if name == 'workday' and 8 <= hour < 16 else
                 16000. if name == 'mixed_load' and 8 <= hour < 12 else
                 8000. if name == 'mixed_load' and 12 <= hour < 16 else 0.)
            rows.append((np.full(8, q), supply.copy()))
        profiles[name] = [rollout(rows, strategy) for strategy in STRATEGIES]
    static = []
    for count, heat in ((1, 2000.), (8, 16000.), (39, 16000.)):
        for ratio in (1.8133474184298843, 1.9, 2.345981921882299):
            rows = frontier([heat]*count, [294.]*count, 270., ratio)
            static.append({'coils': count, 'heat_per_coil_w': heat, 'ratio': ratio,
                           'optimum': min(rows, key=lambda row: row['equivalent_w']), 'points': rows})
    paths = ('team_tools/plant_microbench.py',
             'team/research/nmindui_20261209/nmindui_original.py',
             'smart_buildings/smart_control/simulator/boiler.py',
             'smart_buildings/smart_control/simulator/hot_water_system.py',
             'smart_buildings/smart_control/simulator/pump.py',
             'smart_buildings/smart_control/utils/constants.py')
    return {'schema': 'synthetic-plant-microbench-v1', 'scope': 'SYNTHETIC_PLANT_ONLY_NOT_BUILDING_SCORE',
            'parameters': {'step_s': DT, 'tank_m3': 1.5, 'heating_k_per_min': .5,
                           'pump_efficiency': .98, 'header_resistance': 0., 'valve_kv_m3_h': .108,
                           'initial_water_k': 332., 'ambient_k': 270., 'dynamic_ratio': 1.9},
            'profiles': profiles, 'frontiers': static,
            'source_sha256_lf': {p: hashlib.sha256((ROOT/p).read_bytes().replace(b'\r\n', b'\n')).hexdigest() for p in paths},
            'limits': ['No AHU, zone temperatures, comfort, occupancy, action normalization or building rollout.',
                       'Fixed exogenous requests; hydraulic feasibility is not building/VAV feasibility.',
                       'Equal terminal recharge is an experimental control, not a deployed future feature.',
                       'Equivalent energy uses explicit fuel weights; it is not the official reward or Kaggle score.']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    start, cpu = time.monotonic(), time.process_time()
    receipt = {'status': 'STARTED', 'python': platform.python_version(), 'scope': 'PLANT_ONLY'}
    path = args.output/'run.json'
    path.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    try:
        result = experiment()
        if time.monotonic() - start > 120.:
            raise TimeoutError('microbenchmark120s budget exceeded')
        output = args.output/'plant-results.json'
        output.write_text(json.dumps(result, indent=2, allow_nan=False), encoding='utf-8')
        receipt.update(status='COMPLETED_SYNTHETIC', results_sha256=hashlib.sha256(output.read_bytes()).hexdigest())
    except Exception as exc:
        receipt.update(status='FAILED', error=f'{type(exc).__name__}: {exc}')
        raise
    finally:
        receipt.update(wall_s=time.monotonic()-start, process_cpu_s=time.process_time()-cpu)
        path.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(f"COMPLETED_SYNTHETIC | {output}")


if __name__ == '__main__':
    main()
