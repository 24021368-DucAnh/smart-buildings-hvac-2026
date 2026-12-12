"""Bounded synthetic active-planner profile (not a simulator score or forecast)."""
import argparse
import cProfile
import hashlib
import json
from pathlib import Path
import platform
import pstats
import time

import numpy as np

from team.research.nmindui_20261209.expected_regret import Team3ExpectedRegretPolicy
from team.research.nmindui_20261209.expected_regret_fast import Team3FastExpectedRegretPolicy


def layout(zones):
    """One generic metadata-sized AHU; no data or hidden building identity."""
    names = [f'VAV_{i+1}' for i in range(zones)]
    damper = 'supply_air_damper_percentage_command'
    valve = 'reheat_valve_percentage_command'
    meta = dict(n_continuous_action=5+2*zones, n_discrete_action=2,
        observation_field_names=[f'{z}_zone_air_temperature_sensor' for z in names]
            + ['ahs_ahu_1_outside_air_temperature_sensor', 'hws_supply_water_temperature_sensor',
               'comfort_mode_now', 'num_occupants']
            + [f'{z}_supply_air_flowrate_setpoint' for z in names],
        zone_action_indices={z: {damper: 5+2*i, valve: 6+2*i} for i, z in enumerate(names)},
        ahu_zone_assignments={'ahu_1': [f'room_{i+1}' for i in range(zones)]},
        temp_indices=[0], pressure_indices=[1, 4], recirculation_indices=[2], water_indices=[3],
        comfort_temp_window=[293.15, 297.15], morning_start_hour=6, evening_start_hour=19,
        action_normalization_metadata={})
    obs = np.array([291.]+[295.]*(zones-1)+[260., 332., 1., float(zones)]+[2.]*zones)
    return meta, obs


def run(output, zones=(3, 30, 100), dispatches=32, repeats=3):
    output = Path(output); output.mkdir(parents=True, exist_ok=False)
    rows = []
    for n in zones:
        measurements = {cls.name: [] for cls in (Team3ExpectedRegretPolicy, Team3FastExpectedRegretPolicy)}
        for repeat in range(repeats):
            classes = (Team3ExpectedRegretPolicy, Team3FastExpectedRegretPolicy)
            if repeat % 2:
                classes = classes[::-1]
            for cls in classes:
                meta, obs = layout(n); policy = cls(meta)
                policy.gain[:] = .002; policy.coupling[:] = 10.
                temp = np.linspace(293., 296., n)
                lo, hi, _, _ = policy._targets(obs, temp, 12., 0)
                args = (np.arange(n), temp, lo, hi, np.linspace(-100., 20., n),
                        temp.copy(), 260., 332., np.full(n, 2.), True)
                policy._dispatch(*args)  # warm search and any specialization, outside timed block
                profiler = cProfile.Profile()
                wall = time.perf_counter(); cpu = time.process_time(); profiler.enable()
                for _ in range(dispatches):
                    policy._dispatch(*args)
                profiler.disable()
                measurement = dict(wall_s=time.perf_counter()-wall, cpu_s=time.process_time()-cpu)
                measurements[cls.name].append(measurement)
                with (output/f'{n}-{cls.name}-{repeat}.txt').open('x', encoding='utf-8') as stream:
                    pstats.Stats(profiler, stream=stream).strip_dirs().sort_stats('cumtime').print_stats(25)
        old, fast = [float(np.median([m['wall_s'] for m in measurements[cls.name]]))
                     for cls in (Team3ExpectedRegretPolicy, Team3FastExpectedRegretPolicy)]
        rows.append(dict(zones=n, measurements=measurements, median_speedup=old/fast))
    root = Path(__file__).resolve().parents[1]
    sources = [root/'team/research/nmindui_20261209'/name for name in
               ('economic_horizon.py', 'expected_regret.py', 'expected_regret_fast.py')]
    report = dict(status='VERIFIED_SYNTHETIC_ONLY', platform=platform.platform(),
        python=platform.python_version(), numpy=np.__version__, dispatches=dispatches,
        repeats=repeats, timing_includes_cprofile=True, cold_import_excluded=True, rows=rows,
        source_sha256={p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    (output/'profile.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--dispatches', type=int, choices=range(1, 65), default=32)
    args = parser.parse_args()
    report = run(args.output, dispatches=args.dispatches)
    print(json.dumps([{k: row[k] for k in ('zones', 'median_speedup')} for row in report['rows']]))


if __name__ == '__main__':
    main()
