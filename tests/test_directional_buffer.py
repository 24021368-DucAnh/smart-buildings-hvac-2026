import numpy as np
import pytest
from test_nmindui_pressure_trim import _layout
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy


def make(mode='directional',enabled=True):
    from team.research.nmindui_20261209.directional_buffer import Team3DirectionalBufferPolicy
    meta,obs,_=_layout([[1,2,3]])
    return Team3DirectionalBufferPolicy(meta,buffer_mode=mode,directional_buffer_enabled=enabled),obs


def test_signed_ewma_exactly_decomposes_parent_noise_from_real_innovation():
    p,_=make();p.seen=np.full(3,295.);p.mass=p.seen.copy();p.load[:]=0.;p.mode_step[:]=0.
    record=(np.zeros(3),np.full(3,290.),np.zeros(3),True,p.mass.copy())
    p.applied=[record,record]
    before=p.noise.copy();pred=p._step_model(p.seen,record,p._mode_load(True))
    p._observe(pred+np.array([.2,-.4,2.]))
    np.testing.assert_allclose(p.positive,.95*before/2+.05*np.array([.2,0.,1.]))
    np.testing.assert_allclose(p.negative,.95*before/2+.05*np.array([0.,.4,0.]))
    np.testing.assert_allclose(p.positive+p.negative,p.noise,atol=1e-12)
    np.testing.assert_array_equal(p.buffer_samples,[1,1,1])


def test_warmup_startup_and_released_targets_stay_parent():
    p,obs=make();p.negative[:]=.001;p.positive[:]=.039;p.noise[:]=.04
    expected=Team3FlowPreservingPressurePolicy._targets(p,obs,np.full(3,295.),12.,0)
    actual=p._targets(obs,np.full(3,295.),12.,0)
    for a,b in zip(actual,expected):np.testing.assert_array_equal(a,b)
    p.buffer_samples[:]=48
    expected=Team3FlowPreservingPressurePolicy._targets(p,obs,np.full(3,295.),6.5,0)
    actual=p._targets(obs,np.full(3,295.),6.5,0)
    for a,b in zip(actual,expected):np.testing.assert_array_equal(a,b)
    p.leaving=True;p.released[1]=True;p.sense_dead=False
    expected=Team3FlowPreservingPressurePolicy._targets(p,obs,np.full(3,295.),12.,0)
    actual=p._targets(obs,np.full(3,295.),12.,0)
    assert actual[0][1]==expected[0][1] and actual[1][1]==expected[1][1]
    assert actual[0][0]<expected[0][0] and actual[1][0]>expected[1][0]


def test_half_and_directional_differ_with_same_unclipped_total_budget():
    d,obs=make();h,_=make('symmetric_half')
    for p in (d,h):
        p.buffer_samples[:]=48;p.noise[:]=.04;p.negative[:]=.001;p.positive[:]=.039
    ld,hd,*_=d._targets(obs,np.full(3,295.),12.,0)
    lh,hh,*_=h._targets(obs,np.full(3,295.),12.,0)
    np.testing.assert_allclose((ld-d.comfort[0])+(d.comfort[1]-hd),(lh-h.comfort[0])+(h.comfort[1]-hh))
    assert (ld<lh).all() and (hd<hh).all()


@pytest.mark.parametrize('mode,enabled',[('directional',False),('off',True)])
def test_disabled_actions_and_core_state_match_parent_across_reset(mode,enabled):
    p,obs=make(mode,enabled);meta,_,_=_layout([[1,2,3]]);r=Team3FlowPreservingPressurePolicy(meta)
    for _ in range(2):
        p.reset();r.reset()
        for step in range(64):
            o=obs.copy();o[p.temp_col]=293.+.02*step
            a,b=p.get_action(o),r.get_action(o)
            for k in a:assert a[k].dtype==b[k].dtype and a[k].tobytes()==b[k].tobytes()
            for k in ('noise','gain','mass','load','seen'):np.testing.assert_array_equal(getattr(p,k),getattr(r,k))
        assert p.buffer_zone_steps==0


def test_invalid_raw_observation_resets_support_even_when_parent_repairs_it():
    p,obs=make();p.buffer_samples[:]=80;p.negative[:]=.001;p.positive[:]=p.noise-.001
    o=obs.copy();o[p.temp_col[0]]=np.nan
    p.get_action(o)
    assert p.buffer_samples[0]==0
    np.testing.assert_array_equal(p.buffer_samples[1:],[80,80])
    np.testing.assert_allclose(p.negative[0],p.noise[0]/2)
    p.get_action(obs);assert p.buffer_samples[0]==0  # previous physical observation invalid
    p.get_action(obs);assert p.buffer_samples[0]==1
    assert p.stats.get('guarded_steps',0)==0


def test_enabled_reset_clears_signed_support_and_counters():
    p,_=make();p.buffer_samples[:]=99;p.negative[:]=.2;p.positive[:]=.4;p.buffer_zone_steps=9
    p.reset()
    np.testing.assert_array_equal(p.buffer_samples,np.zeros(3,dtype=int))
    np.testing.assert_array_equal(p.negative,p.noise/2)
    np.testing.assert_array_equal(p.positive,p.noise/2)
    assert p.buffer_zone_steps==p.buffer_eligible_zone_steps==p.buffer_clipped_edges==0
