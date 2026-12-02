"""Kiem tra H1b bang du lieu tong hop, khong chay simulator."""
from copy import deepcopy
from types import SimpleNamespace

import numpy as np
import pytest

from team.policy import module_c
from team.policy.action_validator import ActionValidator
from team.policy.composer import PolicyComposer


def case(ahus=1, zones=4, shuffle=False, unknown=False):
    records = []
    topology = {}
    for k in range(ahus):
        ahu = f'ahu_{k + 1}'
        topology[ahu] = [f'zone_{k + 1}_{j + 1}' for j in range(zones)]
        for field in ['supervisor_run_command', 'supply_air_temperature_setpoint',
                      'supply_air_static_pressure_setpoint', 'recirculation_percentage_command']:
            records.append(dict(device_id='plant', setpoint_name=f'{ahu}_{field}',
                                setpoint_type='DISCRETE' if 'run_command' in field else 'CONTINUOUS'))
    for field in ['supply_water_temperature_setpoint', 'differential_pressure_setpoint', 'supervisor_run_command']:
        records.append(dict(device_id='hws', setpoint_name=field,
                            setpoint_type='DISCRETE' if 'run_command' in field else 'CONTINUOUS'))
    for zone in sum(topology.values(), []):
        for field in ['supply_air_damper_percentage_command', 'reheat_valve_percentage_command']:
            records.append(dict(device_id=zone, setpoint_name=field, setpoint_type='CONTINUOUS'))
    if unknown:
        records.append(dict(device_id='other', setpoint_name='unclassified_control', setpoint_type='CONTINUOUS'))
    if shuffle:
        np.random.default_rng(18).shuffle(records)
    meta = dict(temp_indices=[], pressure_indices=[], recirculation_indices=[], water_indices=[],
                zone_action_indices={}, ahu_zone_assignments=topology)
    indices = {}
    groups = {'CONTINUOUS': [], 'DISCRETE': []}
    norms = {}
    for r in records:
        d, f, kind = r['device_id'], r['setpoint_name'], r['setpoint_type']
        i = len(groups[kind]);groups[kind].append(r);indices[d, f] = i
        lo, hi = ((285., 305.) if 'supply_air_temperature' in f else
                  (310., 350.) if 'water_temperature' in f else
                  (0., 2000.) if 'static_pressure' in f else
                  (0., 20.) if 'differential_pressure' in f else (0., 1.))
        norms[f] = dict(min_native_value=lo, max_native_value=hi,
                        min_normalized_value=-1., max_normalized_value=1.)
        if kind == 'DISCRETE':continue
        if 'supply_air_temperature' in f:meta['temp_indices'].append(i)
        elif 'water_temperature' in f:meta['water_indices'].append(i)
        elif f in ('supply_air_damper_percentage_command', 'reheat_valve_percentage_command'):
            meta['zone_action_indices'].setdefault(d, {})[f] = i
        elif 'recirculation' in f:meta['recirculation_indices'].append(i)
        else:meta['pressure_indices'].append(i)
    meta.update(n_continuous_action=len(groups['CONTINUOUS']), n_discrete_action=len(groups['DISCRETE']),
                action_normalization_metadata=dict(reversed(list(norms.items()))))
    values = {}
    for ahu, zone_ids in topology.items():
        values.update({f'plant_{ahu}_supervisor_run_command':1.,
                       f'plant_{ahu}_supply_air_static_pressure_sensor':400.,
                       f'plant_{ahu}_supply_fan_speed_percentage_command':.5,
                       f'plant_{ahu}_supply_air_flowrate_sensor':5.})
        for zone in zone_ids:
            values.update({f'{zone}_zone_air_temperature_sensor':(297.07 - 295.)/5.,
                           f'{zone}_zone_air_heating_temperature_setpoint_sensor':294.,
                           f'{zone}_zone_air_cooling_temperature_setpoint_sensor':297.,
                           f'{zone}_reheat_valve_percentage_command':-1.,
                           f'{zone}_supply_air_damper_percentage_command':-.6})
    names=list(values)
    if shuffle:np.random.default_rng(33).shuffle(names)
    meta['observation_field_names']=names
    meta['observation_normalization_metadata']={
        'zone_air_temperature_sensor':dict(sample_mean=295.,sample_std=5.),
        'reheat_valve_percentage_command':dict(sample_mean=.5,sample_std=.5)}
    obs=np.array([values[n] for n in names],dtype=np.float32)
    action={'continuous_action':np.zeros(meta['n_continuous_action'],dtype=np.float32),
            'discrete_action':np.ones(meta['n_discrete_action'],dtype=np.int32)}
    for r in groups['CONTINUOUS']:
        d,f=r['device_id'],r['setpoint_name'];i=indices[d,f]
        if 'static_pressure' in f:action['continuous_action'][i]=-.6
        elif 'supply_air_temperature' in f:action['continuous_action'][i]=-.2
        elif f=='reheat_valve_percentage_command':action['continuous_action'][i]=-1.
        elif f=='supply_air_damper_percentage_command':action['continuous_action'][i]=-.6
    spec={k:SimpleNamespace(shape=v.shape,dtype=v.dtype,
          low=np.full(v.shape,-1 if k=='continuous_action' else 0,dtype=v.dtype),
          high=np.ones(v.shape,dtype=v.dtype)) for k,v in action.items()}
    return meta,spec,records,obs,action,indices


def controller(meta,spec,records,**config):
    cls=getattr(module_c,'AdaptiveStaticPressureController',None)
    assert callable(cls),'C05 controller is not implemented'
    return cls(meta,dict(action_spec=spec,local_action_records=records,diagnostics=True,trace=True,**config))


def feature(meta,obs,name,value):
    obs[meta['observation_field_names'].index(name)]=value


def pressure(action,index,span=2000.):
    return (float(action['continuous_action'][index])+1.)*.5*span


def run(c,obs,action,n=3,ctx=None):
    out=None
    for _ in range(n):out=c.adjust(obs,action,ctx or dict(enable_c=True,enable_b=False))
    return out


def equal_action(a,b):
    assert set(a)==set(b)
    for key in a:assert a[key].tobytes()==b[key].tobytes()


def test_no_mapping_is_fail_closed_with_independent_arrays():
    meta,spec,_,obs,action,_=case(ahus=2)
    c=controller(meta,spec,[])
    out=run(c,obs,action)
    equal_action(out,action)
    for key in action:assert not np.shares_memory(out[key],action[key])
    d=c.get_diagnostics()
    assert d['detected_ahus']==2 and d['bound_ahus']==0 and d['modified_timesteps']==0
    assert d['binding_scope']=='UNVERIFIED'


@pytest.mark.parametrize('shape,shuffle',[((1,4),False),((2,3),True)])
def test_named_local_binding_excludes_HWS_unknown_and_ignores_dict_order(shape,shuffle):
    meta,spec,records,_,_,indices=case(*shape,shuffle=shuffle,unknown=True)
    resolve=getattr(module_c,'resolve_local_pressure_bindings',None)
    assert callable(resolve),'Named binding resolver is not implemented'
    bindings=resolve(meta,spec,records)
    expected={indices['plant',f'{ahu}_supply_air_static_pressure_setpoint'] for ahu in meta['ahu_zone_assignments']}
    assert {b['pressure_index'] for b in bindings.values()}==expected
    assert indices['hws','differential_pressure_setpoint'] not in expected
    c=controller(meta,spec,records)
    assert c.action_slots==dict(continuous_action=frozenset(expected),discrete_action=frozenset())
    assert c.get_diagnostics()['binding_scope']=='LOCAL_ONLY'


def test_ambiguous_or_wrong_order_records_cannot_grant_pressure():
    meta,spec,records,obs,action,_=case()
    bad=deepcopy(records);bad.append(deepcopy(bad[0]))
    c=controller(meta,spec,bad)
    assert not c.action_slots['continuous_action']
    equal_action(run(c,obs,action),action)


def test_trim_hand_calculation_only_changes_pressure_after_dwell():
    meta,spec,records,obs,action,indices=case()
    c=controller(meta,spec,records)
    p=indices['plant','ahu_1_supply_air_static_pressure_setpoint']
    equal_action(run(c,obs,action,n=2),action)
    out=c.adjust(obs,action,dict(enable_c=True,enable_b=False))
    assert pressure(out,p)==pytest.approx(350.,abs=1e-3)
    assert out['continuous_action'][p]==pytest.approx(-.65)
    expected=deepcopy(action);expected['continuous_action'][p]=out['continuous_action'][p]
    equal_action(out,expected)
    d=c.get_diagnostics()
    assert d['modified_timesteps']==1 and d['modes']['TRIM']==1


def temperatures(meta,obs,kelvin):
    for zones in meta['ahu_zone_assignments'].values():
        for zone in zones:feature(meta,obs,f'{zone}_zone_air_temperature_sensor',(kelvin-295.)/5.)


def feedback_run(c,meta,obs,action,indices,n):
    outputs=[]
    for _ in range(n):
        out=c.adjust(obs,action,dict(enable_c=True,enable_b=False))
        outputs.append(out)
        for ahu in meta['ahu_zone_assignments']:
            feature(meta,obs,f'plant_{ahu}_supply_air_static_pressure_sensor',
                    pressure(out,indices['plant',f'{ahu}_supply_air_static_pressure_setpoint']))
    return outputs


def test_respond_is_cooling_only_and_diagnostics_capture_requested_pressure():
    meta,spec,records,obs,action,indices=case()
    temperatures(meta,obs,298.)
    c=controller(meta,spec,records)
    out=run(c,obs,action)
    assert pressure(out,indices['plant','ahu_1_supply_air_static_pressure_setpoint'])==pytest.approx(450.,abs=1e-3)
    d=c.get_diagnostics()
    assert d['modes']['RESPOND']==1
    row=d['last_decisions'][0]
    assert row['base_pa']==pytest.approx(400.,abs=1e-3)
    assert row['requested_pa']==pytest.approx(450.,abs=1e-3)
    assert row['correction_pa']==pytest.approx(50.,abs=1e-3)


def test_hold_applies_existing_residual_on_new_Base():
    meta,spec,records,obs,action,indices=case()
    c=controller(meta,spec,records)
    run(c,obs,action)
    temperatures(meta,obs,297.2)
    p=indices['plant','ahu_1_supply_air_static_pressure_setpoint']
    action['continuous_action'][p]=2*450/2000-1
    out=run(c,obs,action,n=1)
    assert pressure(out,p)==pytest.approx(400.,abs=1e-3)


@pytest.mark.parametrize('reason',['heating','reheat','cap','authority'])
def test_recover_moves_existing_residual_to_Base_without_overshoot(reason):
    meta,spec,records,obs,action,indices=case()
    c=controller(meta,spec,records);run(c,obs,action)
    temperatures(meta,obs,298.)
    if reason=='heating':temperatures(meta,obs,293.5)
    elif reason=='reheat':feature(meta,obs,'zone_1_1_reheat_valve_percentage_command',1.)
    elif reason=='cap':feature(meta,obs,'plant_ahu_1_supply_fan_speed_percentage_command',1.)
    else:action['continuous_action'][indices['plant','ahu_1_supply_air_temperature_setpoint']]=1.
    out=run(c,obs,action)
    assert pressure(out,indices['plant','ahu_1_supply_air_static_pressure_setpoint'])==pytest.approx(400.,abs=1e-3)
    assert c.get_diagnostics()['modes']['RECOVER']==1


def test_dwell_and_update_interval_are_separate_gates():
    meta,spec,records,obs,action,indices=case()
    c=controller(meta,spec,records)
    outputs=feedback_run(c,meta,obs,action,indices,4)
    p=indices['plant','ahu_1_supply_air_static_pressure_setpoint']
    assert [pressure(x,p) for x in outputs]==pytest.approx([400,400,350,350],abs=1e-3)
    temperatures(meta,obs,298.)
    # Doi mode o call 5: call 6 den lich nhung chua du 3 quan sat.
    outputs=feedback_run(c,meta,obs,action,indices,5)
    assert [pressure(x,p) for x in outputs]==pytest.approx([350,350,350,350,400],abs=1e-3)


@pytest.mark.parametrize('cap',['full','missing_speed','missing_flow'])
def test_airflow_cap_or_unknown_cap_never_authorizes_positive_pressure(cap):
    meta,spec,records,obs,action,indices=case()
    temperatures(meta,obs,298.)
    if cap=='full':feature(meta,obs,'plant_ahu_1_supply_fan_speed_percentage_command',1.)
    else:
        field='plant_ahu_1_'+('supply_fan_speed_percentage_command' if cap=='missing_speed' else 'supply_air_flowrate_sensor')
        i=meta['observation_field_names'].index(field);meta['observation_field_names'].pop(i);obs=np.delete(obs,i)
    c=controller(meta,spec,records)
    equal_action(run(c,obs,action,n=6),action)


def test_floor_evidence_stops_useless_accumulation_below_measured_floor():
    meta,spec,records,obs,action,indices=case()
    c=controller(meta,spec,records)
    run(c,obs,action)
    # Sensor van 400 sau lenh 350: synthetic floor response, khong simulator.
    out=run(c,obs,action,n=6)
    assert pressure(out,indices['plant','ahu_1_supply_air_static_pressure_setpoint'])==pytest.approx(350.,abs=1e-3)
    assert c.get_diagnostics()['last_decisions'][0]['floor_seen'] is True


@pytest.mark.parametrize('bound,base,new_base,expected',[('low',20.,60.,40.),('high',1980.,1940.,1960.)])
def test_bounds_track_emitted_residual_instead_of_unissued_correction(bound,base,new_base,expected):
    meta,spec,records,obs,action,indices=case()
    if bound=='high':temperatures(meta,obs,298.)
    feature(meta,obs,'plant_ahu_1_supply_air_static_pressure_sensor',base)
    p=indices['plant','ahu_1_supply_air_static_pressure_setpoint']
    action['continuous_action'][p]=2*base/2000-1
    c=controller(meta,spec,records)
    out=run(c,obs,action)
    assert pressure(out,p)==pytest.approx(0. if bound=='low' else 2000.,abs=1e-3)
    temperatures(meta,obs,297.2)
    action['continuous_action'][p]=2*new_base/2000-1
    out=run(c,obs,action,n=1)
    assert pressure(out,p)==pytest.approx(expected,abs=1e-3)


def test_correction_bounds_rate_and_quantization_with_repeated_response():
    meta,spec,records,obs,action,indices=case()
    temperatures(meta,obs,298.)
    c=controller(meta,spec,records)
    outputs=feedback_run(c,meta,obs,action,indices,24)
    p=indices['plant','ahu_1_supply_air_static_pressure_setpoint']
    values=[pressure(x,p) for x in outputs]
    assert values[-1]==pytest.approx(700.,abs=1e-3)
    assert max(values)<=700.+1e-3
    assert max(np.diff(values))<=50.+1e-3
    assert c.get_diagnostics()['last_decisions'][0]['residual_fraction']<=.15+1e-7


@pytest.mark.parametrize('failure',['nan','missing_band','invalid_band','invalid_std','invalid_run','invalid_pressure'])
def test_invalid_features_hard_fallback_and_rewarm_instead_of_stale_residual(failure):
    meta,spec,records,obs,action,indices=case()
    if failure=='missing_band':
        i=meta['observation_field_names'].index('zone_1_1_zone_air_heating_temperature_setpoint_sensor')
        meta['observation_field_names'].pop(i);obs=np.delete(obs,i)
        c=controller(meta,spec,records)
        equal_action(run(c,obs,action),action)
    elif failure=='invalid_std':
        meta['observation_normalization_metadata']['zone_air_temperature_sensor']['sample_std']=-1
        c=controller(meta,spec,records);equal_action(run(c,obs,action),action)
    else:
        c=controller(meta,spec,records)
        feedback_run(c,meta,obs,action,indices,6)
        bad=obs.copy()
        name,value={'nan':('zone_1_1_zone_air_temperature_sensor',np.nan),
                    'invalid_band':('zone_1_1_zone_air_heating_temperature_setpoint_sensor',300.),
                    'invalid_run':('plant_ahu_1_supervisor_run_command',.5),
                    'invalid_pressure':('plant_ahu_1_supply_air_static_pressure_sensor',-1.)}[failure]
        feature(meta,bad,name,value)
        equal_action(run(c,bad,action,n=1),action)
        equal_action(run(c,obs,action,n=2),action)
        out=run(c,obs,action,n=1)
        assert pressure(out,indices['plant','ahu_1_supply_air_static_pressure_setpoint'])==pytest.approx(350.,abs=1e-3)
    assert c.get_diagnostics()['fallbacks']['INVALID_FEATURES']>=1


@pytest.mark.parametrize('ctx,reason',[(dict(enable_c=False,enable_b=False),'C_DISABLED'),
                                     (dict(enable_c=True,enable_b=True),'B_HANDOFF_UNRESOLVED')])
def test_disabled_or_B_unreviewed_is_immediate_hard_fallback_bypassing_correction_rate(ctx,reason):
    meta,spec,records,obs,action,indices=case()
    c=controller(meta,spec,records)
    feedback_run(c,meta,obs,action,indices,9)
    equal_action(c.adjust(obs,action,ctx),action)
    assert c.get_diagnostics()['fallbacks'][reason]==1
    equal_action(run(c,obs,action,n=2),action)


def test_Base_OFF_and_episode_reset_clear_adaptive_state():
    meta,spec,records,obs,action,indices=case()
    c=controller(meta,spec,records);run(c,obs,action)
    off=deepcopy(action);off['discrete_action'][indices['plant','ahu_1_supervisor_run_command']]=0
    equal_action(run(c,obs,off,n=1),off)
    equal_action(run(c,obs,action,n=2),action)
    c.reset()
    equal_action(run(c,obs,action,n=2),action)
    assert c.get_diagnostics()['modified_timesteps']==0


def test_startup_waits_for_actual_run_feedback_not_just_Base_request():
    meta,spec,records,obs,action,_=case()
    c=controller(meta,spec,records)
    feature(meta,obs,'plant_ahu_1_supervisor_run_command',0.)
    equal_action(run(c,obs,action,n=6),action)
    feature(meta,obs,'plant_ahu_1_supervisor_run_command',1.)
    equal_action(run(c,obs,action,n=2),action)
    assert not np.array_equal(run(c,obs,action,n=1)['continuous_action'],action['continuous_action'])


def test_Base_jump_bookkeeping_does_not_stick_in_fallback_forever():
    meta,spec,records,obs,action,indices=case()
    c=controller(meta,spec,records);run(c,obs,action)
    p=indices['plant','ahu_1_supply_air_static_pressure_setpoint']
    action['continuous_action'][p]=2*800/2000-1
    feature(meta,obs,'plant_ahu_1_supply_air_static_pressure_sensor',800.)
    equal_action(run(c,obs,action,n=1),action)
    out=feedback_run(c,meta,obs,action,indices,3)[-1]
    assert pressure(out,p)==pytest.approx(750.,abs=1e-3)
    assert c.get_diagnostics()['fallbacks']['BASE_JUMP']==1


def test_action_spec_subset_uses_full_normalizer_inverse_and_stays_in_bounds():
    meta,spec,records,obs,action,indices=case()
    p=indices['plant','ahu_1_supply_air_static_pressure_setpoint']
    spec['continuous_action'].high[p]=0.
    action['continuous_action'][p]=-.02
    feature(meta,obs,'plant_ahu_1_supply_air_static_pressure_sensor',980.)
    temperatures(meta,obs,298.)
    c=controller(meta,spec,records)
    out=run(c,obs,action)
    assert out['continuous_action'][p]==pytest.approx(0.,abs=1e-6)
    assert pressure(out,p)==pytest.approx(1000.,abs=1e-3)


def test_ownership_input_immutability_and_Composer_integration_with_B_off():
    meta,spec,records,obs,action,indices=case(ahus=2,zones=3,shuffle=True,unknown=True)
    original=deepcopy((meta,obs,action))
    c=controller(meta,spec,records)
    outputs=feedback_run(c,meta,obs.copy(),action,indices,3)
    validator=ActionValidator(meta,spec,verified_pressure_indices=c.action_slots['continuous_action'])
    validator.validate_update('C',action,outputs[-1],c.action_slots)
    for key in action:assert not np.shares_memory(outputs[-1][key],action[key])
    np.testing.assert_array_equal(obs,original[1]);equal_action(action,original[2]);assert meta==original[0]
    class FixedBase:
        def __init__(self,*args):pass
        def get_action(self,obs):return deepcopy(action)
    composer=PolicyComposer(meta,spec,enable_c=True,base_factory=FixedBase,
        module_factories={'C':module_c.AdaptiveStaticPressureController},
        module_configs={'C':dict(action_spec=spec,local_action_records=records)},
        verified_pressure_indices=c.action_slots['continuous_action'])
    out=None
    for _ in range(3):out=composer.get_action(obs)
    for ahu in meta['ahu_zone_assignments']:
        assert pressure(out,indices['plant',f'{ahu}_supply_air_static_pressure_setpoint'])==pytest.approx(350.,abs=1e-3)
    composer.reset()
    equal_action(composer.get_action(obs),action)


def test_diagnostics_are_optional_bounded_snapshots_not_unbounded_traces():
    meta,spec,records,obs,action,_=case()
    c=module_c.AdaptiveStaticPressureController(meta,dict(action_spec=spec,local_action_records=records))
    run(c,obs,action,n=6)
    d=c.get_diagnostics();assert not d['enabled'] and 'last_decisions' not in d
    c=controller(meta,spec,records);run(c,obs,action,n=6)
    d=c.get_diagnostics();assert len(d['last_decisions'])==1
    d['modes']['TRIM']=999;d['last_decisions'].clear()
    assert c.get_diagnostics()['modes']['TRIM']!=999
    assert len(c.get_diagnostics()['last_decisions'])==1


@pytest.mark.parametrize('config',[dict(e_on=0),dict(gamma=0),dict(rho=1.1),dict(M=0),dict(M=True),dict(M=2.5)])
def test_invalid_control_parameters_are_not_silent_defaults(config):
    meta,spec,records,_,_,_=case()
    with pytest.raises(ValueError):controller(meta,spec,records,**config)


def test_mode_counts_are_timesteps_and_distinct_from_AHU_steps():
    meta,spec,records,obs,action,_=case(ahus=2,zones=3)
    c=controller(meta,spec,records);run(c,obs,action)
    d=c.get_diagnostics()
    assert d['modes']['TRIM']==1
    assert d['mode_ahu_steps']['TRIM']==2
    assert d['modified_timesteps']==1 and d['modified_ahu_steps']==2


def test_invalid_one_AHU_does_not_suppress_other_verified_AHU():
    meta,spec,records,obs,action,indices=case(ahus=2,zones=3,shuffle=True)
    feature(meta,obs,'zone_1_1_zone_air_temperature_sensor',np.nan)
    c=controller(meta,spec,records);out=run(c,obs,action)
    assert pressure(out,indices['plant','ahu_1_supply_air_static_pressure_setpoint'])==pytest.approx(400.,abs=1e-3)
    assert pressure(out,indices['plant','ahu_2_supply_air_static_pressure_setpoint'])==pytest.approx(350.,abs=1e-3)


def test_raw_training_indices_cannot_grant_local_or_inference_ownership():
    meta,spec,_,obs,action,_=case()
    c=module_c.AdaptiveStaticPressureController(meta,dict(action_spec=spec,
            verified_ahu_bindings={'ahu_1':dict(pressure_index=1,verified=True)}))
    assert not c.action_slots['continuous_action']
    equal_action(run(c,obs,action),action)


def test_historical_public_dictionary_named_bindings_match_two_building_layouts():
    import ast
    import csv
    from pathlib import Path
    import re
    root=Path(__file__).resolve().parents[1]
    rows=list(csv.DictReader((root/'team/data_dictionary_fields.csv').open()))
    for scenario in sorted({r['scenario'] for r in rows}):
        actions=[r for r in rows if r['scenario']==scenario and r['kind'] in ('continuous_action','discrete_action')]
        meta=dict(n_continuous_action=sum(r['kind']=='continuous_action' for r in actions),
                  n_discrete_action=sum(r['kind']=='discrete_action' for r in actions),
                  temp_indices=[],pressure_indices=[],water_indices=[],recirculation_indices=[],zone_action_indices={},
                  action_normalization_metadata={})
        config=(root/'smart_buildings/training_scenarios'/scenario/'config.gin').read_text()
        meta['ahu_zone_assignments']={ahu:ast.literal_eval(rooms) for ahu,rooms in re.findall(r'^(ahu_\d+)_rooms\s*=\s*(\[.*\])$',config,re.M)}
        records=[]
        expected={}
        for r in actions:
            i,f,d=int(r['index']),r['measurement'],r['device']
            records.append(dict(device_id=d,setpoint_name=f,setpoint_type='CONTINUOUS' if r['kind']=='continuous_action' else 'DISCRETE'))
            if r['kind']=='discrete_action':continue
            meta['action_normalization_metadata'][f]=dict(min_native_value=float(r['native_min']),max_native_value=float(r['native_max']),min_normalized_value=-1.,max_normalized_value=1.)
            if f.endswith('supply_air_temperature_setpoint'):meta['temp_indices'].append(i)
            elif f=='supply_water_temperature_setpoint':meta['water_indices'].append(i)
            elif f in ('supply_air_damper_percentage_command','reheat_valve_percentage_command'):
                meta['zone_action_indices'].setdefault(d,{})[f]=i
            elif 'recirculation' in f:meta['recirculation_indices'].append(i)
            else:
                meta['pressure_indices'].append(i)
                if f.endswith('supply_air_static_pressure_setpoint'):
                    expected[f.removesuffix('_supply_air_static_pressure_setpoint')]=i
        spec={k:SimpleNamespace(shape=(meta[n],),dtype=np.dtype(dt),low=lo,high=1)
              for k,n,dt,lo in [('continuous_action','n_continuous_action','float32',-1),
                                ('discrete_action','n_discrete_action','int32',0)]}
        bindings=module_c.resolve_local_pressure_bindings(meta,spec,records)
        assert {ahu:b['pressure_index'] for ahu,b in bindings.items()}==expected


@pytest.mark.parametrize('broken',['pressure_missing','SAT_inverted'])
def test_one_AHU_bad_normalizer_does_not_remove_other_legal_binding(broken):
    meta,spec,records,obs,action,indices=case(ahus=2,zones=3)
    if broken=='pressure_missing':
        del meta['action_normalization_metadata']['ahu_2_supply_air_static_pressure_setpoint']
    else:
        meta['action_normalization_metadata']['ahu_2_supply_air_temperature_setpoint']['max_native_value']=280.
    c=controller(meta,spec,records)
    good=indices['plant','ahu_1_supply_air_static_pressure_setpoint']
    bad=indices['plant','ahu_2_supply_air_static_pressure_setpoint']
    assert c.action_slots['continuous_action']=={good}
    out=run(c,obs,action)
    assert pressure(out,good)==pytest.approx(350.,abs=1e-3)
    assert out['continuous_action'][bad]==action['continuous_action'][bad]
    assert c.get_diagnostics()['bound_ahus']==1
    assert c.get_diagnostics()['skipped_ahus']==1
