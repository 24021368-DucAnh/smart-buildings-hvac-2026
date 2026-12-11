"""R08 contracts; user executes runtime checks, not the packaging agent."""
from unittest.mock import patch
import numpy as np
import pytest
from team.research.nmindui_20261209.anticipatory_boost import (
    Team3AnticipatoryBoostPolicy as R08, required_boost_target,
)
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy as R04
from test_nmindui_pressure_trim import _layout, _assert_same_action


def test_target_decay_witness_needs_boost_before_current_pressure_threshold():
    coil=np.array([16000.]);supply=np.array([294.]);current_water=350.
    current_pressure=1.03*float(np.max(coil/(R04.COIL_WK*(current_water-supply))))**2
    target_pressure=1.03*float(np.max(coil/(R04.COIL_WK*(332.-supply))))**2
    assert current_pressure<9<target_pressure
    decision=required_boost_target(coil,supply,332.)
    assert decision['status']=='RAISE' and 332.<decision['target']<350.


def test_existing_boost_target_is_never_shortened():
    decision=required_boost_target([16000.],[294.],350.)
    assert decision['target']==350. and decision['status']=='UNCHANGED'


def test_formula_supports_all_coils_at_nominal_pressure_and_only_raises_target():
    coil=np.array([5000.,18000.,0.]); supply=np.array([285.,290.,305.])
    result=required_boost_target(coil,supply,332.)
    assert result['status']=='RAISE'
    assert 332. < result['target'] <= 350.
    want=coil/(R04.COIL_WK*np.maximum(result['target']-supply,1.))
    assert 1.03*max(want)**2 <= 9.+1e-10
    assert result['target'] == pytest.approx(max(332.,290.+18000./(R04.COIL_WK*np.sqrt(9./1.03))))


@pytest.mark.parametrize('coil,supply,baseline,reason',[
    ([0.,.5],[285.,290.],350.,'NO_HEATING'),
    ([50000.],[290.],350.,'INFEASIBLE'),
    ([10000.],[290.],332.,'UNCHANGED'),
    ([10000.],[290.],310.,'INACTIVE_TARGET'),
])
def test_unraisable_cases_retain_original(coil,supply,baseline,reason):
    result=required_boost_target(coil,supply,baseline)
    assert result['target']==baseline and result['status']==reason


@pytest.mark.parametrize('coil,supply', [([float('nan')],[285.]),([-1.],[285.]),([2.,3.],[285.])])
def test_invalid_formula_inputs_fail_explicitly(coil,supply):
    with pytest.raises(ValueError):required_boost_target(coil,supply,350.)


@pytest.mark.parametrize('normalizers',[False,True])
def test_disabled_is_exact_r04_over_multiple_observations_and_reset(normalizers):
    meta,obs,_=_layout([[1,3],[2,4]],different_normalizers=normalizers)
    base=R04(meta); candidate=R08(meta,anticipatory_boost_enabled=False)
    for k in range(4):
        reading=obs.copy();reading[0]+=np.float32(.03*k);before=reading.copy()
        _assert_same_action(base.get_action(reading),candidate.get_action(reading))
        np.testing.assert_array_equal(before,reading)
    base.reset();candidate.reset()
    _assert_same_action(base.get_action(obs),candidate.get_action(obs))
    assert candidate.experiment_diagnostics()['r08_raised_steps']==0


def _prepared(normalized=False):
    meta,obs,_=_layout([[1,2],[3]])
    meta['action_normalization_metadata']['supply_water_temperature_setpoint']={
        'min_native_value':310.,'max_native_value':350.,
        'min_normalized_value':-1.,'max_normalized_value':1.}
    if normalized:
        meta['action_normalization_metadata']['supply_water_temperature_setpoint']={
            'min_native_value':300.,'max_native_value':360.,
            'min_normalized_value':-.8,'max_normalized_value':.9}
    candidate=R08(meta)
    candidate.heat_clock=0;candidate.k=20;candidate.boost_until=-1
    candidate._r08_plans=[
        (np.array([0,1]),np.array([5000.,10000.]),np.array([285.,290.])),
        (np.array([2]),np.array([18000.]),np.array([290.]))]
    continuous=np.zeros(candidate.n_continuous,dtype=np.float32)
    continuous[candidate.water_slot[0]]=np.float32(candidate._encode('supply_water_temperature_setpoint',332.,310.,350.))
    action={'continuous_action':continuous,'discrete_action':np.ones(candidate.n_discrete,dtype=np.int32)}
    return candidate,action


@pytest.mark.parametrize('normalized',[False,True])
def test_water_only_mutation_uses_global_requested_load_and_float32_ceiling(normalized):
    candidate,action=_prepared(normalized)
    before={k:v.copy() for k,v in action.items()}
    result=candidate._reset_water_action(action)
    slot=candidate.water_slot[0]
    assert result['continuous_action'][slot] > before['continuous_action'][slot]
    np.testing.assert_array_equal(np.delete(result['continuous_action'],slot),np.delete(before['continuous_action'],slot))
    np.testing.assert_array_equal(result['discrete_action'],before['discrete_action'])
    for key in action:np.testing.assert_array_equal(action[key],before[key])
    assert candidate.r08_raised_steps==1
    assert candidate.r08_max_predicted_pressure_excess<=1e-9
    assert candidate.r08_max_target_reduction_k==0


def test_incomplete_capture_or_bad_metadata_never_changes_action():
    candidate,action=_prepared()
    candidate._r08_plans.pop()
    _assert_same_action(candidate._reset_water_action(action),action)
    assert candidate.r08_capture_errors==1
    candidate,action=_prepared()
    candidate.act_norm['supply_water_temperature_setpoint']={'min_native_value':350.,'max_native_value':310.}
    _assert_same_action(candidate._reset_water_action(action),action)
    assert candidate.r08_metadata_errors==1


def test_missing_water_slot_retains_action_and_reset_clears_counters():
    candidate,action=_prepared();candidate.water_slot=[]
    _assert_same_action(candidate._reset_water_action(action),action)
    assert candidate.r08_missing_water_steps==1
    candidate.reset()
    assert candidate.r08_missing_water_steps==candidate.r08_raised_steps==0


def test_enabled_whole_step_preserves_nonwater_channels_at_same_observation():
    meta,obs,_=_layout([[1,2],[3]])
    meta['action_normalization_metadata']['supply_water_temperature_setpoint']={
        'min_native_value':310.,'max_native_value':350.,
        'min_normalized_value':-1.,'max_normalized_value':1.}
    base=R04(meta);candidate=R08(meta)
    obs[base.water_col]=np.float32(350.)
    base.boost_until=candidate.boost_until=-1
    def planned(self,group,temp,low,high,load,mass,outside,water,max_flow,engaged):
        coil=np.full(group.size,16000.);supply=np.full(group.size,294.)
        conductance=coil/(self.DISCHARGE_LIMIT-294.)
        return {'run':1,'pressure':2000.,'setpoint':294.,'recirc':.7,
            'damper':conductance/(self.AIR_WK*max_flow),'conductance':conductance,
            'supply':supply,'coil':coil,'miss':0.}
    # Fix the same requested plan for both; retain actual R04 _decide and R08
    # capture/encoding/history paths so an enabled no-op cannot pass.
    with patch.object(R04,'_dispatch',planned):
        expected=base.get_action(obs);actual=candidate.get_action(obs)
    slot=candidate.water_slot[0]
    np.testing.assert_array_equal(np.delete(expected['continuous_action'],slot),np.delete(actual['continuous_action'],slot))
    np.testing.assert_array_equal(expected['discrete_action'],actual['discrete_action'])
    assert actual['continuous_action'][slot] > expected['continuous_action'][slot]
    assert candidate.r08_raised_steps==1
    assert (candidate.k,candidate.heat_clock,candidate.boost_until)==(base.k,base.heat_clock,base.boost_until)
    # Observer remembers the real current-water delivered heat, not a counterfactual.
    for a,b in zip(base.applied[-1][:3],candidate.applied[-1][:3]):np.testing.assert_array_equal(a,b)
    assert candidate.r08_capture_errors==candidate.r08_metadata_errors==0


@pytest.mark.parametrize('normalized',[False,True])
def test_final_native_protobuf_float_supports_near_boundary_demand(normalized):
    from smart_buildings.smart_control.utils.bounded_action_normalizer import BoundedActionNormalizer
    from smart_buildings.smart_control.proto.smart_control_building_pb2 import SingleActionRequest
    candidate,action=_prepared(normalized)
    target=340.000005
    candidate._r08_plans[-1][1][0]=(target-290.)*R04.COIL_WK*np.sqrt(9./1.03)
    result=candidate._reset_water_action(action)
    info=candidate.act_norm['supply_water_temperature_setpoint']
    normalizer=BoundedActionNormalizer(info['min_native_value'],info['max_native_value'],
                                      info['min_normalized_value'],info['max_normalized_value'])
    native=SingleActionRequest(continuous_value=float(normalizer.setpoint_value(
        result['continuous_action'][candidate.water_slot[0]]))).continuous_value
    assert native>=target
    q=np.concatenate([x[1] for x in candidate._r08_plans]);s=np.concatenate([x[2] for x in candidate._r08_plans])
    assert 1.03*np.max(q/(R04.COIL_WK*np.maximum(native-s,1.)))**2<=9.+1e-9
    assert candidate.r08_raised_steps==1


def test_requirement_below_baseline_is_not_activation():
    candidate,action=_prepared()
    target=331.999995
    candidate._r08_plans[-1][1][0]=(target-290.)*R04.COIL_WK*np.sqrt(9./1.03)
    result=candidate._reset_water_action(action)
    _assert_same_action(result,action)
    assert candidate.r08_raised_steps==0


@pytest.mark.parametrize('info',[None,{}, {'min_native_value':310.,'max_native_value':350.}])
def test_missing_or_partial_normalization_retains_r04_and_is_reported(info):
    candidate,action=_prepared()
    candidate.act_norm['supply_water_temperature_setpoint']=info
    _assert_same_action(candidate._reset_water_action(action),action)
    assert candidate.r08_metadata_errors==1


def test_missing_vav_and_aliased_water_role_fail_closed():
    candidate,action=_prepared()
    candidate.members=candidate.members[:1];candidate._r08_plans=candidate._r08_plans[:1]
    _assert_same_action(candidate._reset_water_action(action),action)
    assert candidate.r08_capture_errors==1
    candidate,action=_prepared()
    slot=int(candidate.sat_slot[0]);candidate.water_slot=[slot]
    action['continuous_action'][slot]=np.float32(candidate._encode('supply_water_temperature_setpoint',332.,310.,350.))
    _assert_same_action(candidate._reset_water_action(action),action)
    assert candidate.r08_metadata_errors==1
