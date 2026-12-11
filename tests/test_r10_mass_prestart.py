import numpy as np
import pytest
from team.research.nmindui_20261209.mass_prestart import Team3MassPrestartPolicy as R10,mass_prestart_low
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy as R04
from test_nmindui_pressure_trim import _layout,_assert_same_action

def test_warm_air_with_cold_mass_keeps_early_heating_target():
    a=mass_prestart_low([294.5],[275.],[294.1],[296.9],[294.1],[282.],2.,1.)
    b=mass_prestart_low([294.5],[294.5],[294.1],[296.9],[294.1],[282.],2.,1.)
    np.testing.assert_array_equal(a,[294.1]);np.testing.assert_array_equal(b,[282.])

def test_hot_air_precooling_veto_survives_cold_mass():
    r=mass_prestart_low([299.],[275.],[294.1],[296.9],[294.1],[282.],2.,1.)
    np.testing.assert_array_equal(r,[294.1])

@pytest.mark.parametrize('mass',[None,[float('nan')],[275.,276.]])
def test_invalid_mass_rejected(mass):
    with pytest.raises(ValueError):mass_prestart_low([294.5],mass,[294.1],[296.9],[294.1],[282.],2.,1.)

def test_flag_off_exact_actions_and_reset():
    meta,obs,_=_layout([[1,3],[2,4]],different_normalizers=True)
    a,b=R04(meta),R10(meta,mass_prestart_enabled=False)
    for _ in range(4):_assert_same_action(a.get_action(obs),b.get_action(obs))
    a.reset();b.reset();_assert_same_action(a.get_action(obs),b.get_action(obs))

def test_missing_mass_keeps_baseline_and_comfort_mode_targets_unchanged():
    meta,obs,_=_layout([[1,2]]);a,b=R04(meta),R10(meta)
    estimate=np.array([275.,294.5]);obs[a.now_col]=0
    x=a._targets(obs,estimate,4.,0);y=b._targets(obs,estimate,4.,0)
    np.testing.assert_array_equal(x[0],y[0]);assert b.r10_target_errors==1
    obs[a.now_col]=1;b.mass=np.array([275.,275.])
    x=a._targets(obs,estimate,6.,0);y=b._targets(obs,estimate,6.,0)
    np.testing.assert_array_equal(x[0],y[0]);np.testing.assert_array_equal(x[1],y[1])
