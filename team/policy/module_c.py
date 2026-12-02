"""H1b ap suat AHU; binding local tach rieng voi bang chung Kaggle."""
from collections import Counter
from collections.abc import Mapping
from copy import deepcopy

import numpy as np

from team.policy.action_validator import ActionValidator, ContractError


_ZONE_FIELDS = ('supply_air_damper_percentage_command', 'reheat_valve_percentage_command')


def _snapshot(value):
    """Nhan duoc MappingProxy tu Composer ma khong sua container dau vao."""
    if isinstance(value, Mapping):
        return {key: _snapshot(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return tuple(_snapshot(item) for item in value)
    return deepcopy(value)


def _normalization(metadata, field):
    """Doc bounds cua dung field, khong suy actuator tu khoang so."""
    n = metadata['action_normalization_metadata'][field]
    values = tuple(float(n[k]) for k in ('min_native_value', 'max_native_value',
                                        'min_normalized_value', 'max_normalized_value'))
    lo, hi, a, b = values
    if not np.isfinite(values).all() or lo >= hi or a >= b:
        raise ValueError('Invalid normalization bounds')
    return values


def _native(value, norm):
    lo, hi, a, b = norm
    value = float(value)
    if not np.isfinite(value) or not a <= value <= b:
        raise ValueError('Invalid normalized request')
    return lo + (value - a) * (hi - lo) / (b - a)


def resolve_local_pressure_bindings(metadata, action_spec, action_records):
    """Doi chieu records co ten theo API local; khong chung nhan mapping Kaggle.

    Caller phai cung cap records tu public action API va luu provenance rieng.
    Khong nhan bang index tu building ID hay co verified tu khai.
    """
    try:
        metadata, action_spec = _snapshot(metadata), _snapshot(action_spec)
        ActionValidator(metadata, action_spec)
        if not isinstance(action_records, (list, tuple)) or not action_records:
            return {}
        pairs, counts = {}, {'CONTINUOUS': 0, 'DISCRETE': 0}
        for record in action_records:
            get = record.__getitem__ if isinstance(record, Mapping) else lambda k: getattr(record, k)
            device, field, kind = (get(k) for k in ('device_id', 'setpoint_name', 'setpoint_type'))
            if not isinstance(device, str) or not isinstance(field, str) or kind not in counts:
                return {}
            if (device, field) in pairs or (kind == 'DISCRETE') != ('supervisor_run_command' in field):
                return {}
            index = counts[kind]; counts[kind] += 1
            pairs[device, field] = (kind, index)
            if kind == 'DISCRETE':
                continue
            if 'supply_air_temperature' in field:
                allowed = metadata['temp_indices']
            elif 'supply_water_temperature_setpoint' in field:
                allowed = metadata['water_indices']
            elif field in _ZONE_FIELDS:
                if metadata['zone_action_indices'].get(device, {}).get(field) != index:
                    return {}
                continue
            elif 'recirculation' in field:
                allowed = metadata['recirculation_indices']
            else:
                allowed = metadata['pressure_indices']
            if index not in allowed:
                return {}
        if (counts['CONTINUOUS'] != metadata['n_continuous_action'] or
                counts['DISCRETE'] != metadata['n_discrete_action']):
            return {}
        result = {}
        for ahu, rooms in metadata['ahu_zone_assignments'].items():
            candidates = [(d, f) for d, f in pairs if
                          (d == ahu and f == 'supply_air_static_pressure_setpoint') or
                          f == f'{ahu}_supply_air_static_pressure_setpoint']
            if len(candidates) != 1:
                continue
            device, pressure_field = candidates[0]
            prefix = pressure_field.removesuffix('supply_air_static_pressure_setpoint')
            temperature_field, run_field = prefix + 'supply_air_temperature_setpoint', prefix + 'supervisor_run_command'
            needed = [(device, pressure_field), (device, temperature_field), (device, run_field)]
            if any(key not in pairs for key in needed):
                continue
            p, t, run = (pairs[key] for key in needed)
            if [p[0], t[0], run[0]] != ['CONTINUOUS', 'CONTINUOUS', 'DISCRETE']:
                continue
            zone_ids = []
            for room in rooms:
                zone = room if room in metadata['zone_action_indices'] else (
                    'VAV_' + room[5:] if isinstance(room, str) and room.startswith('room_') else None)
                if zone not in metadata['zone_action_indices'] or zone in zone_ids:
                    break
                zone_ids.append(zone)
            else:
                if not zone_ids:
                    continue
                try:
                    norm = _normalization(metadata, pressure_field)
                    sat_norm = _normalization(metadata, temperature_field)
                    spec = action_spec['continuous_action']
                    low = float(np.broadcast_to(spec.low, spec.shape)[p[1]])
                    high = float(np.broadcast_to(spec.high, spec.shape)[p[1]])
                    plo, phi = max(norm[0], _native(low, norm)), min(norm[1], _native(high, norm))
                    if plo < 0 or plo >= phi:
                        continue
                    result[ahu] = dict(pressure_index=p[1], temperature_index=t[1], run_index=run[1],
                                       device_id=device, pressure_field=pressure_field,
                                       temperature_field=temperature_field, run_field=run_field,
                                       zone_ids=tuple(zone_ids), pressure_norm=norm, sat_norm=sat_norm,
                                       low=plo, high=phi)
                except (KeyError, TypeError, ValueError, AttributeError):
                    # Loi cua mot AHU khong xoa binding hop le cua AHU khac.
                    continue
        return result
    except (KeyError, TypeError, ValueError, AttributeError, ContractError):
        return {}


class AdaptiveStaticPressureController:
    """Chi sua pressure AHU co binding local; thieu bang chung thi giu upstream."""

    def __init__(self, metadata, config):
        self._meta = _snapshot(metadata)
        config = _snapshot(config)
        self.e_on = float(config.get('e_on', .25))
        self.gamma = float(config.get('gamma', .025))
        self.rho = float(config.get('rho', .15))
        self.M = config.get('M', 3)
        if (not np.isfinite([self.e_on, self.gamma, self.rho]).all() or self.e_on <= 0
                or self.gamma <= 0 or not 0 < self.rho <= 1 or isinstance(self.M, (bool, np.bool_))
                or not isinstance(self.M, (int, np.integer)) or self.M < 1):
            raise ValueError('Invalid H1b parameters')
        self.e_off = self.e_on / 2
        self._diagnostics = bool(config.get('diagnostics', False))
        self._trace = bool(config.get('trace', False))
        self._bindings = resolve_local_pressure_bindings(
            self._meta, config.get('action_spec'), config.get('local_action_records'))
        self.action_slots = dict(continuous_action=frozenset(b['pressure_index'] for b in self._bindings.values()),
                                 discrete_action=frozenset())
        names = list(self._meta.get('observation_field_names', ()))
        self._obs_indices = {name: i for i, name in enumerate(names)} if len(set(names)) == len(names) else {}
        self.reset()

    def reset(self):
        """Xoa ca state va thong ke cho episode moi."""
        self._state = {ahu: self._empty_state() for ahu in self._bindings}
        self._stats = dict(calls=0, modified_timesteps=0, modified_ahu_steps=0,
                           modes=Counter({k: 0 for k in ('TRIM', 'RESPOND', 'HOLD', 'RECOVER')}),
                           mode_ahu_steps=Counter({k: 0 for k in ('TRIM', 'RESPOND', 'HOLD', 'RECOVER')}),
                           fallbacks=Counter())
        self._last = []

    @staticmethod
    def _empty_state():
        return dict(r=0., age=0, tick=0, vote=None, streak=0,
                    last_base=None, last_issued=None, last_on=False)

    def get_diagnostics(self):
        """Tra snapshot nho, khong ghi file hoac giu lich su theo timestep."""
        result = dict(enabled=self._diagnostics, detected_ahus=len(self._meta.get('ahu_zone_assignments', {})),
                      bound_ahus=len(self._bindings),
                      skipped_ahus=len(self._meta.get('ahu_zone_assignments', {})) - len(self._bindings),
                      binding_scope='LOCAL_ONLY' if self._bindings else 'UNVERIFIED',
                      **deepcopy(self._stats))
        if self._trace and self._diagnostics:
            result['last_decisions'] = deepcopy(self._last)
        return result

    def _read(self, obs, device, measurement, optional=False):
        name = f'{device}_{measurement}'
        if optional and name not in self._obs_indices:
            return None
        value = float(obs[self._obs_indices[name]])
        n = self._meta.get('observation_normalization_metadata', {}).get(measurement, {})
        mean, std = float(n.get('sample_mean', 0.)), float(n.get('sample_std', 1.))
        if not np.isfinite([value, mean, std]).all() or std <= 0:
            raise ValueError('Invalid observation or normalization')
        return value * std + mean

    def _features(self, obs, action, b):
        temperatures, heating, cooling, valves = [], [], [], []
        for zone in b['zone_ids']:
            t = self._read(obs, zone, 'zone_air_temperature_sensor')
            low = self._read(obs, zone, 'zone_air_heating_temperature_setpoint_sensor')
            high = self._read(obs, zone, 'zone_air_cooling_temperature_setpoint_sensor')
            if not 0 < low < high or t <= 0:
                raise ValueError('Invalid Kelvin band')
            temperatures.append(t); heating.append(max(low - t, 0.)); cooling.append(max(t - high, 0.))
            field = 'reheat_valve_percentage_command'
            index = self._meta['zone_action_indices'][zone][field]
            requested = _native(action['continuous_action'][index], _normalization(self._meta, field))
            observed = self._read(obs, zone, field, optional=True)
            if not 0 <= requested <= 1 or observed is not None and not -1e-7 <= observed <= 1 + 1e-7:
                raise ValueError('Invalid valve fraction')
            valves.append(max(requested, observed) if observed is not None else None)
        run = self._read(obs, b['device_id'], b['run_field'])
        if run not in (0., 1.):
            raise ValueError('Invalid run state')
        prefix = b['pressure_field'].removesuffix('supply_air_static_pressure_setpoint')
        measured = self._read(obs, b['device_id'], prefix + 'supply_air_static_pressure_sensor', optional=True)
        speed = self._read(obs, b['device_id'], prefix + 'supply_fan_speed_percentage_command', optional=True)
        flow = self._read(obs, b['device_id'], prefix + 'supply_air_flowrate_sensor', optional=True)
        if (measured is not None and measured < 0 or speed is not None and not 0 <= speed <= 1 + 1e-7
                or flow is not None and flow < 0):
            raise ValueError('Invalid pressure or airflow feedback')
        sat = _native(action['continuous_action'][b['temperature_index']], b['sat_norm'])
        return dict(h=max(heating), c=max(cooling), c90=float(np.quantile(cooling, .9)),
                    quiet=all(v is not None and v <= .05 for v in valves),
                    base=_native(action['continuous_action'][b['pressure_index']], b['pressure_norm']),
                    requested_on=action['discrete_action'][b['run_index']] == 1, on=run == 1.,
                    cooling_authority=any(c > 0 for c in cooling) and all(
                        t - sat >= self.e_on for t, c in zip(temperatures, cooling) if c > 0),
                    measured=measured, cap=(speed >= .99 if speed is not None and flow is not None
                                          and speed > 0 and flow > 0 else None),
                    fraction_out=float(np.mean(np.maximum(heating, cooling) > self.e_off)))

    def _choose_mode(self, f, state, b):
        """Uu tien bao ve heating, roi moi xet authority cooling va TRIM."""
        recover = 'RECOVER' if abs(state['r']) > 1e-12 else 'HOLD'
        if f['h'] > self.e_off or not f['quiet']:
            return recover
        if f['c90'] >= self.e_on or f['c'] >= 2 * self.e_on:
            return 'RESPOND' if f['cooling_authority'] and f['cap'] is False else recover
        if max(f['h'], f['c']) <= self.e_off:
            next_target = f['base'] + max(-self.rho, state['r'] - self.gamma) * (b['high'] - b['low'])
            if f['floor_seen'] and next_target <= f['measured'] + .005 * (b['high'] - b['low']):
                return 'HOLD'
            return 'TRIM'
        return 'HOLD'

    def _update_residual(self, state, mode):
        """Buoc correction huu han, RECOVER khong vuot qua zero."""
        if mode == 'RECOVER':
            return float(np.sign(state['r']) * max(0., abs(state['r']) - self.gamma))
        change = self.gamma if mode == 'RESPOND' else -self.gamma if mode == 'TRIM' else 0.
        return float(np.clip(state['r'] + change, -self.rho, self.rho))

    def _emit_pressure(self, output, action, b, base, residual):
        """Gioi han pressure request va luu residual thuc su da phat sau float32."""
        span = b['high'] - b['low']
        target = float(np.clip(base + residual * span, b['low'], b['high']))
        if residual != 0. and target != base:
            lo, hi, a, z = b['pressure_norm']
            encode = lambda value: a + (value - lo) * (z - a) / (hi - lo)
            lower = encode(max(b['low'], base - self.rho * span))
            upper = encode(min(b['high'], base + self.rho * span))
            value = np.float32(encode(target))
            # Lam tron vao phia trong mien hop le, khong tang quyen boi float32.
            if float(value) < lower:value = np.nextafter(value, np.float32(np.inf))
            if float(value) > upper:value = np.nextafter(value, np.float32(-np.inf))
            output['continuous_action'][b['pressure_index']] = value
        emitted = _native(output['continuous_action'][b['pressure_index']], b['pressure_norm'])
        return (emitted - base) / span, emitted

    def _record(self, ahu, mode, reason, state, f=None):
        """Chi giu mot snapshot gan nhat moi AHU, khong ghi log I/O."""
        if not self._diagnostics:
            return
        if mode == 'FALLBACK':self._stats['fallbacks'][reason] += 1
        else:self._stats['mode_ahu_steps'][mode] += 1
        if self._trace:
            base = f['base'] if f else None
            requested = state['last_issued']
            self._last.append(dict(ahu=ahu, mode=mode, reason=reason, base_pa=base,
                                   correction_pa=requested - base if requested is not None and base is not None else None,
                                   requested_pa=requested, residual_fraction=state['r'],
                                   floor_seen=f.get('floor_seen', False) if f else None,
                                   flow_cap=f['cap'] if f else None))

    def adjust(self, obs, action, ctx):
        """Sao chep action, B tat van cho phep C hoat dong doc lap."""
        output = {key: value.copy() for key, value in action.items()}
        ctx = ctx or {}
        if self._diagnostics:self._stats['calls'] += 1
        self._last = []
        reason = 'C_DISABLED' if not ctx.get('enable_c', True) else (
            'B_HANDOFF_UNRESOLVED' if ctx.get('enable_b', False) else None)
        if reason:
            for ahu in self._state:self._state[ahu] = self._empty_state()
            if self._diagnostics:self._stats['fallbacks'][reason] += 1
            return output
        if self._diagnostics:
            self._stats['fallbacks']['MAPPING_UNVERIFIED'] += (
                len(self._meta.get('ahu_zone_assignments', {})) - len(self._bindings))
        changed = False
        seen_modes = set()
        for ahu, b in self._bindings.items():
            state = self._state[ahu]
            try:
                f = self._features(obs, action, b)
            except (KeyError, IndexError, ValueError, TypeError):
                self._state[ahu] = state = self._empty_state()
                self._record(ahu, 'FALLBACK', 'INVALID_FEATURES', state)
                continue
            span = b['high'] - b['low']
            f['floor_seen'] = bool(f['on'] and state['last_on'] and f['measured'] is not None
                                   and state['last_issued'] is not None
                                   and f['measured'] > state['last_issued'] + .005 * span)
            mode, reason = 'HOLD', 'NO_DEMAND_CHANGE'
            if not f['requested_on'] or not f['on']:
                self._state[ahu] = state = self._empty_state()
                mode, reason = 'FALLBACK', 'BASE_OFF' if not f['requested_on'] else 'AWAITING_RUN_FEEDBACK'
            elif state['last_base'] is not None and abs(f['base'] - state['last_base']) > 4 * self.gamma * span:
                self._state[ahu] = state = self._empty_state()
                mode, reason = 'FALLBACK', 'BASE_JUMP'
            else:
                state['age'] += 1; state['tick'] += 1
                desired = self._choose_mode(f, state, b)
                state['streak'] = state['streak'] + 1 if desired == state['vote'] else 1
                state['vote'] = desired
                if state['age'] < self.M:reason = 'WARMUP'
                elif state['tick'] % self.M:reason = 'UPDATE_INTERVAL'
                elif state['streak'] < self.M:reason = 'DWELL'
                else:mode, reason = desired, 'CONTROL_UPDATE'
                residual = self._update_residual(state, mode)
                state['r'], _ = self._emit_pressure(output, action, b, f['base'], residual)
            # Cap nhat moc ca khi fallback, tranh BASE_JUMP lap mai hoac floor sai.
            state['last_base'] = f['base']
            state['last_issued'] = _native(output['continuous_action'][b['pressure_index']], b['pressure_norm'])
            state['last_on'] = f['on'] and f['requested_on']
            modified = output['continuous_action'][b['pressure_index']] != action['continuous_action'][b['pressure_index']]
            changed |= bool(modified)
            if self._diagnostics:self._stats['modified_ahu_steps'] += int(modified)
            self._record(ahu, mode, reason, state, f)
            if mode != 'FALLBACK':seen_modes.add(mode)
        if self._diagnostics:
            self._stats['modified_timesteps'] += int(changed)
            self._stats['modes'].update(seen_modes)
        return output
