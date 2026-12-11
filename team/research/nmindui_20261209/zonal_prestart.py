"""R09 experiment: zone-specific heating prestart on frozen R04.

Inherited sources/license in PROVENANCE.json. Codex-assisted. Not a comfort,
energy or return guarantee; R04 stays the baseline.
"""
import math
import numpy as np
from .pressure_trim import Team3FlowPreservingPressurePolicy


def zonal_prestart_low(estimate, comfort_low, comfort_high, base_low, idle_low, wait, lead_scale):
    arrays=[np.asarray(x,dtype=float) for x in (estimate,comfort_low,comfort_high,base_low,idle_low)]
    t,lo,hi,base,idle=arrays
    if (t.ndim!=1 or not t.size or any(x.shape!=t.shape or not np.isfinite(x).all() for x in arrays)
            or not math.isfinite(wait) or wait<0 or not math.isfinite(lead_scale) or lead_scale<=0
            or np.any(lo>hi)):
        raise ValueError('finite matching target arrays and valid wait/scale required')
    p=Team3FlowPreservingPressurePolicy
    gap=np.maximum(np.maximum(lo-t,t-hi),0.)
    lead=np.clip((p.LEAD_BASE_HOURS+p.LEAD_HOURS_PER_K*gap)*lead_scale,
                 p.LEAD_MIN_HOURS,p.LEAD_MAX_HOURS)
    delay=(wait>lead)&(t<=hi)
    return np.where(delay,np.minimum(base,idle),base)


class Team3ZonalPrestartPolicy(Team3FlowPreservingPressurePolicy):
    name='team3_zonal_prestart_r09'

    def __init__(self,building_meta_data,action_spec=None,*,zonal_prestart_enabled=True):
        self.zonal_prestart_enabled=bool(zonal_prestart_enabled)
        super().__init__(building_meta_data,action_spec)

    def reset(self):
        super().reset()
        self.r09_decisions=self.r09_preheat_steps=self.r09_changed_steps=0
        self.r09_delayed_zone_steps=self.r09_target_errors=0

    def _targets(self,obs,estimate,hour,day):
        low,high,now,engaged=super()._targets(obs,estimate,hour,day)
        if not self.zonal_prestart_enabled:return low,high,now,engaged
        self.r09_decisions+=1
        if now or not engaged:return low,high,now,engaged
        self.r09_preheat_steps+=1
        try:
            margin=np.clip(self.BASE_MARGIN+self.MARGIN_SIGMA*self.noise,self.BASE_MARGIN,self.MAX_MARGIN)
            revised=zonal_prestart_low(estimate,self.comfort[0]+margin,self.comfort[1]-margin,
                low,np.full(self.nz,self.comfort[0]-self.SETBACK_COLD),
                self._hours_to_start(hour,day),self.lead_scale)
            changed=int(np.count_nonzero(revised<low))
            self.r09_delayed_zone_steps+=changed
            self.r09_changed_steps+=int(changed>0)
            return revised,high,now,engaged
        except (ValueError,TypeError,IndexError,OverflowError):
            self.r09_target_errors+=1
            return low,high,now,engaged

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
            'r09_flag_enabled':int(self.zonal_prestart_enabled),'r09_zone_count':int(self.nz),
            **{key:int(getattr(self,key)) for key in ('r09_decisions','r09_preheat_steps',
                'r09_changed_steps','r09_delayed_zone_steps','r09_target_errors')}}
