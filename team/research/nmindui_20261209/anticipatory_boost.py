"""Experimental R08: anticipate water-target decay on frozen R04.

Codex-assisted implementation. Inherited controller source/license attribution
is in PROVENANCE.json and NOTICE. This is not an energy/comfort guarantee; R04 remains baseline.
"""
import math
import numpy as np
from .pressure_trim import Team3FlowPreservingPressurePolicy


def required_boost_target(coil, supply, baseline_target):
    """Anticipate pressure after water cools to the baseline target, not now."""
    q,s=np.asarray(coil,dtype=float),np.asarray(supply,dtype=float)
    if (q.ndim!=1 or q.shape!=s.shape or not q.size or not np.isfinite(q).all()
        or not np.isfinite(s).all() or np.any(q<0) or not math.isfinite(baseline_target)):
        raise ValueError('finite matching nonnegative coil/supply arrays required')
    original=float(baseline_target)
    result={'target':original,'required':0.,'status':'UNCHANGED'}
    if not np.any(q>1.):return {**result,'status':'NO_HEATING'}
    if original<332. or original>350.:return {**result,'status':'INACTIVE_TARGET'}
    coefficient=Team3FlowPreservingPressurePolicy.COIL_WK
    active=q>0.
    required=float(np.max(s[active]+q[active]/(coefficient*math.sqrt(9./1.03))))
    if not math.isfinite(required):raise ValueError('nonfinite water requirement')
    result['required']=required
    if required>350.:return {**result,'status':'INFEASIBLE'}
    target=max(original,float(np.clip(required,332.,350.)))
    return {**result,'target':target,'status':'RAISE' if target>original else 'UNCHANGED'}


class Team3AnticipatoryBoostPolicy(Team3FlowPreservingPressurePolicy):
    name='team3_anticipatory_boost_r08'
    COUNT_KEYS=('r08_flag_enabled','r08_decisions','r08_heating_decisions','r08_raised_steps',
        'r08_infeasible_steps','r08_idle_steps','r08_missing_water_steps','r08_capture_errors',
        'r08_metadata_errors','r08_bound_violations')
    FLOAT_KEYS=('r08_target_increase_k_sum','r08_max_target_increase_k',
        'r08_max_target_reduction_k','r08_max_predicted_pressure_excess')

    def __init__(self,building_meta_data,action_spec=None,*,anticipatory_boost_enabled=True):
        self.anticipatory_boost_enabled=bool(anticipatory_boost_enabled)
        super().__init__(building_meta_data,action_spec)

    def reset(self):
        super().reset()
        for key in (*self.COUNT_KEYS,*self.FLOAT_KEYS):setattr(self,key,0)
        self.r08_flag_enabled=int(self.anticipatory_boost_enabled)
        self._r08_plans=[]

    def _dispatch(self,*args):
        plan=super()._dispatch(*args)
        if self.anticipatory_boost_enabled:
            try:
                self._r08_plans.append((np.array(args[0],copy=True),
                    np.array(plan['coil'],copy=True),np.array(plan['supply'],copy=True)))
            except Exception:
                self.r08_capture_errors+=1
        return plan

    def _decide(self,obs):
        if not self.anticipatory_boost_enabled:return super()._decide(obs)
        self._r08_plans=[]
        action=super()._decide(obs)
        self.r08_decisions+=1
        return self._reset_water_action(action)

    def _reset_water_action(self,action):
        if not self.water_slot:
            self.r08_missing_water_steps+=1
            return action
        try:
            expected=[tuple(g.tolist()) for g in self.members if g.size]
            observed=[tuple(g.tolist()) for g,_,_ in self._r08_plans]
            if observed!=expected or not expected:raise ValueError('incomplete groups')
            flat=np.concatenate([g for g,_,_ in self._r08_plans])
            if not np.array_equal(np.sort(flat),np.arange(self.nz)):raise ValueError('incomplete/duplicate zone capture')
            coil,supply=np.zeros(self.nz),np.full(self.nz,290.)
            for group,q,s in self._r08_plans:
                if q.shape!=group.shape or s.shape!=group.shape:raise ValueError('bad group shape')
                coil[group],supply[group]=q,s
            if not np.isfinite(coil).all() or not np.isfinite(supply).all() or np.any(coil<0):
                raise ValueError('invalid coil/supply')
        except (ValueError,TypeError,IndexError):
            self.r08_capture_errors+=1
            return action
        if not np.any(coil>1.):
            self.r08_idle_steps+=1
            return action
        self.r08_heating_decisions+=1
        # Source _decide increments k after choosing this target. Read the exact
        # controller decision, not an approximate inverse of its float32 action.
        original=self.HOT_WATER_IDLE
        if self.heat_clock<24:
            original=self.HOT_WATER_BOOST if self.k-1<self.boost_until else self.HOT_WATER_ACTIVE
        try:
            info=self.act_norm.get('supply_water_temperature_setpoint')
            fields=('min_native_value','max_native_value','min_normalized_value','max_normalized_value')
            if not isinstance(info,dict) or not all(k in info for k in fields):
                raise ValueError('explicit complete water normalization required')
            lo,hi,nlo,nhi=(float(info[k]) for k in fields)
            slot=int(self.water_slot[0])
            roles=np.concatenate([np.asarray(getattr(self,name),dtype=int).reshape(-1)
                for name in ('sat_slot','pressure_slot','recirc_slot','damper_slot','valve_slot')])
            if (not all(math.isfinite(v) for v in (lo,hi,nlo,nhi)) or lo>332. or hi<350.
                or hi<=lo or not -1.<=nlo<nhi<=1. or len(self.water_slot)!=1
                or slot in roles or not 0<=slot<len(action['continuous_action'])):
                raise ValueError('unsupported water normalization')
            encoded_original=np.float32(np.clip(self._encode('supply_water_temperature_setpoint',original,310.,350.),-1.,1.))
            if action['continuous_action'][slot]!=encoded_original:raise ValueError('R04 target/action binding')
            # Match public normalizer's divide-then-multiply on the np.float32
            # action, followed by the ActionRequest protobuf's native float32.
            decode=lambda value:float(np.float32(((value-nlo)/(nhi-nlo))*(hi-lo)+lo))
            effective_original=decode(encoded_original)
            if abs(effective_original-original)>1e-4:raise ValueError('water native precision unsupported')
            decision=required_boost_target(coil,supply,original)
            if decision['status']=='INFEASIBLE':
                self.r08_infeasible_steps+=1
                return action
            if decision['status']!='RAISE':return action
            target=decision['target']
            native=np.float32(target)
            if float(native)<target:native=np.nextafter(native,np.float32(np.inf))
            # Re-encode native ceilings, not ULPs near normalized zero (which can
            # share the same native value). Unsupported coarse mappings retain R04.
            for _ in range(4):
                encoded=np.float32(self._encode('supply_water_temperature_setpoint',float(native),310.,350.))
                physical=decode(encoded)
                if physical>=target:break
                native=np.nextafter(native,np.float32(np.inf))
            else:
                self.r08_infeasible_steps+=1
                return action
            if encoded<=encoded_original or physical<=effective_original:return action
            predicted=float(np.clip(1.03*np.max(coil/(self.COIL_WK*np.maximum(physical-supply,1.)))**2,0.,20.))
            if not (332.<=physical<=350. and physical>=effective_original) or predicted>9.+1e-9:
                self.r08_bound_violations+=1
                return action
        except (ValueError,TypeError,IndexError,OverflowError):
            self.r08_metadata_errors+=1
            return action
        result={**action,'continuous_action':action['continuous_action'].copy()}
        result['continuous_action'][slot]=encoded
        self.r08_raised_steps+=1
        increase=physical-effective_original
        self.r08_target_increase_k_sum+=increase
        self.r08_max_target_increase_k=max(self.r08_max_target_increase_k,increase)
        self.r08_max_target_reduction_k=max(self.r08_max_target_reduction_k,effective_original-physical)
        self.r08_max_predicted_pressure_excess=max(self.r08_max_predicted_pressure_excess,predicted-9.)
        return result

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
                **{key:getattr(self,key) for key in (*self.COUNT_KEYS,*self.FLOAT_KEYS)}}
