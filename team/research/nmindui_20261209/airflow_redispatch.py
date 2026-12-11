"""R11: recompute zone flows/coils once after R04 pressure trim.

Codex-assisted. NOTICE/PROVENANCE.json retain upstream attribution. Guards are
same-state model checks, not future comfort, physical energy or score guarantees.
"""
import math
import numpy as np
from .pressure_trim import Team3FlowPreservingPressurePolicy, Team3HeatBalancePolicy, trim_pressure


def plan_metrics(policy,plan,args):
    group,temp,low,high,load,mass,outside,water,max_flow,engaged=args
    gain,tie=policy.gain[group],policy.coupling[group]
    flow,supply,coil=(np.asarray(plan[k],dtype=float) for k in ('conductance','supply','coil'))
    if any(x.shape!=temp.shape or not np.isfinite(x).all() or np.any(x<0) for x in (flow,supply,coil)):
        raise ValueError('finite matching nonnegative plan arrays required')
    weights=policy.last_flow[group];back=float(np.sum(weights*temp)/max(np.sum(weights),1e-9))
    fan=float(flow.sum()/policy.AIR_WK*max(plan['pressure'],policy.PRESSURE_FLOOR)
              /policy.FAN_EFFICIENCY*(2-plan['recirc']))
    mixed=plan['recirc']*back+(1-plan['recirc'])*outside
    cooling=float(flow.sum()*max(mixed-supply[0],0.)/policy.COOLING_COP)
    after=(temp+gain*(coil+flow*supply+load+tie*mass))/(1+gain*(flow+tie))
    miss=np.maximum(low-after,0.)+np.maximum(after-high,0.)
    if not math.isfinite(fan+cooling) or not np.isfinite(miss).all():raise ValueError('nonfinite plan metrics')
    return {'electric_w':fan+cooling,'fan_w':fan,'cooling_w':cooling,'coil_w':float(coil.sum()),'miss':miss}


class Team3PostTrimRedispatchPolicy(Team3FlowPreservingPressurePolicy):
    name='team3_posttrim_redispatch_r11'

    def __init__(self,building_meta_data,action_spec=None,*,redispatch_enabled=True):
        self.redispatch_enabled=bool(redispatch_enabled)
        super().__init__(building_meta_data,action_spec)

    def reset(self):
        super().reset()
        for key in ('r11_decisions','r11_dispatches','r11_eligible_plans','r11_refined_plans','r11_errors','r11_max_extra_grid_rows'):
            setattr(self,key,0)
        for key in ('r11_electric_w_before_sum','r11_electric_w_after_sum','r11_coil_w_before_sum',
                    'r11_coil_w_after_sum','r11_max_miss_increase_k','r11_max_coil_increase_w',
                    'r11_max_flow_increase_w_per_k','r11_max_pressure_increase_pa'):
            setattr(self,key,0.)

    def _decide(self,obs):
        action=super()._decide(obs)
        if self.redispatch_enabled:self.r11_decisions+=1
        return action

    def _dispatch(self,*args):
        trim_count=self.trimmed_plans
        baseline=super()._dispatch(*args)
        if not self.redispatch_enabled:return baseline
        self.r11_dispatches+=1
        if not baseline['run'] or self.trimmed_plans==trim_count:return baseline
        self.r11_eligible_plans+=1
        try:before=plan_metrics(self,baseline,args)
        except (ValueError,TypeError,IndexError,OverflowError):
            self.r11_errors+=1;return baseline
        self.r11_electric_w_before_sum+=before['electric_w'];self.r11_coil_w_before_sum+=before['coil_w']
        chosen=baseline;after=before;original=self.grid_p,self.grid_s,self.grid_r
        try:
            self.grid_p,self.grid_s,self.grid_r=(np.array([baseline[k]]) for k in ('pressure','setpoint','recirc'))
            self.r11_max_extra_grid_rows=1
            proposal=Team3HeatBalancePolicy._dispatch(self,*args)
            if proposal['run']:
                pressure,dampers=trim_pressure(proposal['pressure'],proposal['damper'],floor_pa=self.PRESSURE_FLOOR)
                proposal={**proposal,'pressure':pressure,'damper':dampers}
                metrics=plan_metrics(self,proposal,args)
                dc=float(np.max(proposal['coil']-baseline['coil']))
                dg=float(np.max(proposal['conductance']-baseline['conductance']))
                dp=float(proposal['pressure']-baseline['pressure'])
                dm=float(np.max(metrics['miss']-before['miss']))
                stable=(proposal['setpoint']==baseline['setpoint'] and proposal['recirc']==baseline['recirc']
                    and np.array_equal(proposal['supply'],baseline['supply']))
                improved=(metrics['electric_w']<before['electric_w']-1e-8 or metrics['coil_w']<before['coil_w']-1e-8)
                if (stable and max(dc,dg,dp,dm)<=1e-8 and metrics['electric_w']<=before['electric_w']+1e-8 and improved):
                    chosen,after=proposal,metrics;self.r11_refined_plans+=1
                    for key,value in (('r11_max_coil_increase_w',dc),('r11_max_flow_increase_w_per_k',dg),
                                      ('r11_max_pressure_increase_pa',dp),('r11_max_miss_increase_k',dm)):
                        setattr(self,key,max(getattr(self,key),value))
        except (ValueError,TypeError,IndexError,OverflowError):self.r11_errors+=1
        finally:self.grid_p,self.grid_s,self.grid_r=original
        self.r11_electric_w_after_sum+=after['electric_w'];self.r11_coil_w_after_sum+=after['coil_w']
        return chosen

    def experiment_diagnostics(self):
        # Inherited trim metrics describe the coarse R04 reference operation;
        # these additional modeled sums describe the redispatch proposals.
        return {**super().experiment_diagnostics(),'r11_flag_enabled':int(self.redispatch_enabled),
            'r11_group_count':sum(int(g.size>0) for g in self.members),
            **{k:v for k,v in vars(self).items() if k.startswith('r11_')}}
