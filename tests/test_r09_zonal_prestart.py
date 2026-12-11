import numpy as np
import pytest

from team.research.nmindui_20261209.zonal_prestart import (
    Team3ZonalPrestartPolicy as R09, zonal_prestart_low,
)
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy as R04
from test_nmindui_pressure_trim import _layout,_assert_same_action


def test_cold_zone_global_prestart_does_not_force_warm_zone_to_start_early():
    estimate=np.array([275.,294.5]);low=np.array([276.,294.1]);before=low.copy()
    result=zonal_prestart_low(estimate,[294.1,294.1],[296.9,296.9],low,[282.,282.],2.,1.)
    np.testing.assert_array_equal(result,[276.,282.])
    np.testing.assert_array_equal(low,before)


def test_last_half_hour_and_zones_needing_precooling_keep_original_target():
    result=zonal_prestart_low([294.5,299.],[294.1]*2,[296.9]*2,[294.1]*2,[282.]*2,.5,1.)
    np.testing.assert_array_equal(result,[294.1]*2)
    result=zonal_prestart_low([294.5,299.],[294.1]*2,[296.9]*2,[294.1]*2,[282.]*2,2.,1.)
    np.testing.assert_array_equal(result,[282.,294.1])


@pytest.mark.parametrize('estimate,wait,scale',[([np.nan],2.,1.),([294.],-1.,1.),([294.],2.,0.)])
def test_invalid_inputs_rejected(estimate,wait,scale):
    with pytest.raises(ValueError):zonal_prestart_low(estimate,[294.1],[296.9],[294.1],[282.],wait,scale)


def test_occupied_targets_and_upper_targets_unchanged():
    meta,obs,_=_layout([[1,2]])
    a,b=R04(meta),R09(meta)
    estimate=np.array([275.,294.5])
    x=a._targets(obs,estimate,6.,0);y=b._targets(obs,estimate,6.,0)
    for i in (0,1):np.testing.assert_array_equal(x[i],y[i])
    assert x[2:]==y[2:]
    obs[b.now_col]=0.
    x=a._targets(obs,estimate,4.,0);y=b._targets(obs,estimate,4.,0)
    np.testing.assert_array_equal(x[1],y[1]);assert x[2:]==y[2:]
    assert y[0][0]==x[0][0] and y[0][1]<x[0][1]
    assert b.experiment_diagnostics()['r09_changed_steps']==1


def test_disabled_is_exact_r04_over_actions_and_reset():
    meta,obs,_=_layout([[1,3],[2,4]],different_normalizers=True)
    a,b=R04(meta),R09(meta,zonal_prestart_enabled=False)
    for k in range(6):
        reading=obs.copy();reading[0]+=.03*k
        _assert_same_action(a.get_action(reading),b.get_action(reading))
    a.reset();b.reset();_assert_same_action(a.get_action(obs),b.get_action(obs))
    assert b.experiment_diagnostics()['r09_changed_steps']==0


def test_reset_clears_activation_and_delay_never_raises_heating_target():
    meta,obs,_=_layout([[1,2]]);p=R09(meta);obs[p.now_col]=0.
    p._targets(obs,np.array([275.,294.5]),4.,0)
    assert p.experiment_diagnostics()['r09_delayed_zone_steps']>0
    p.reset();assert p.experiment_diagnostics()['r09_delayed_zone_steps']==0
    result=zonal_prestart_low([275.,294.5],[294.1]*2,[296.9]*2,[274.,281.],[282.]*2,2.,1.)
    np.testing.assert_array_equal(result,[274.,281.])
