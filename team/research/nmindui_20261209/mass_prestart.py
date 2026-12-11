"""R10 research: include inherited observer mass in zonal prestart lead.

Codex-assisted; no comfort/energy guarantee. Inherited attribution in NOTICE.
"""
import numpy as np
from .pressure_trim import Team3FlowPreservingPressurePolicy
from .zonal_prestart import zonal_prestart_low


def mass_prestart_low(estimate,mass,comfort_low,comfort_high,base_low,idle_low,wait,lead_scale):
    t,m=np.asarray(estimate,dtype=float),np.asarray(mass,dtype=float)
    if t.ndim!=1 or m.shape!=t.shape or not np.isfinite(m).all():
        raise ValueError('finite mass estimate matching air required')
    revised=zonal_prestart_low(np.minimum(t,m),comfort_low,comfort_high,base_low,idle_low,wait,lead_scale)
    return np.where(t>np.asarray(comfort_high),base_low,revised)


class Team3MassPrestartPolicy(Team3FlowPreservingPressurePolicy):
    name='team3_mass_prestart_r10'

    def __init__(self,building_meta_data,action_spec=None,*,mass_prestart_enabled=True):
        self.mass_prestart_enabled=bool(mass_prestart_enabled)
        super().__init__(building_meta_data,action_spec)

    def reset(self):
        super().reset()
        self.r10_decisions=self.r10_preheat_steps=self.r10_changed_steps=0
        self.r10_delayed_zone_steps=self.r10_target_errors=0

    def _targets(self,obs,estimate,hour,day):
        low,high,now,engaged=super()._targets(obs,estimate,hour,day)
        if not self.mass_prestart_enabled:return low,high,now,engaged
        self.r10_decisions+=1
        if now or not engaged:return low,high,now,engaged
        self.r10_preheat_steps+=1
        try:
            margin=np.clip(self.BASE_MARGIN+self.MARGIN_SIGMA*self.noise,self.BASE_MARGIN,self.MAX_MARGIN)
            revised=mass_prestart_low(estimate,self.mass,self.comfort[0]+margin,self.comfort[1]-margin,
                low,np.full(self.nz,self.comfort[0]-self.SETBACK_COLD),
                self._hours_to_start(hour,day),self.lead_scale)
            changed=int(np.count_nonzero(revised<low));self.r10_delayed_zone_steps+=changed
            self.r10_changed_steps+=int(changed>0)
            return revised,high,now,engaged
        except (ValueError,TypeError,IndexError,OverflowError):
            self.r10_target_errors+=1
            return low,high,now,engaged

    def experiment_diagnostics(self):
        return {**super().experiment_diagnostics(),
            'r10_flag_enabled':int(self.mass_prestart_enabled),'r10_zone_count':int(self.nz),
            **{k:int(getattr(self,k)) for k in ('r10_decisions','r10_preheat_steps','r10_changed_steps',
                'r10_delayed_zone_steps','r10_target_errors')}}
