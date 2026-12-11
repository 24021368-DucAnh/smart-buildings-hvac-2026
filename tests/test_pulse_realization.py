import numpy as np
import pytest
from test_nmindui_pressure_trim import _layout
from test_two_step_pulse import _toy
from team.research.nmindui_20261209.recovered_pulse import Team3RecoveredPulsePolicy


def test_diagnostic_keeps_actions_model_and_reset_identical():
    from team_tools.pulse_realization import PulseRealizationPolicy
    meta,obs,_=_layout([[1,2,3],[4,5]])
    p=PulseRealizationPolicy(meta);ref=Team3RecoveredPulsePolicy(meta)
    for _ in range(2):
        p.reset();ref.reset();p.k=ref.k=24
        for step in range(18):
            o=obs.copy();o[p.temp_col]=293.+.06*step
            a,b=p.get_action(o),ref.get_action(o)
            for key in a:assert a[key].dtype==b[key].dtype and a[key].tobytes()==b[key].tobytes()
            for key in ('gain','mass','load','noise','seen'):
                np.testing.assert_array_equal(getattr(p,key),getattr(ref,key))
        assert p.identity_checks==18 and p.diagnostic_errors==0
    p.reset();assert p.identity_checks==0 and p.events==[]


def test_selected_pulse_records_frozen_first_and_coast_predictions():
    from team_tools.pulse_realization import PulseRealizationPolicy
    _,args,_=_toy();meta,_,_=_layout([[1,2,3]])
    p=PulseRealizationPolicy(meta);p.gain[:]=.002;p.coupling[:]=10.;p.pulse_eligible[:]=True
    plan=p._dispatch(*args)
    assert p.pulse_selected_plans==1 and len(p.events)==1
    event=p.events[0];first=p._predict(args[0],args[1],args[5],args[4],plan)
    np.testing.assert_allclose(event['first'],first)
    np.testing.assert_allclose(event['coast'],p._coast_after_first(args[0],first,args[5],args[4]))
    p.gain[:]=.01
    np.testing.assert_allclose(event['first'],first)


def test_one_step_plan_and_two_step_first_reading_are_not_conflated():
    from team_tools.pulse_realization import PulseRealizationPolicy
    _,args,_=_toy();meta,obs,_=_layout([[1,2,3]])
    p=PulseRealizationPolicy(meta);p.gain[:]=.002;p.coupling[:]=10.;p.pulse_eligible[:]=True
    p._dispatch(*args);event=p.events[0]
    p.pulse_enabled=False;p.k=1;p._dispatch(*args)
    assert event['next_run']==1 and 'first_reading' not in event
    p.k=2;p._match_readings(np.full(3,296.))
    np.testing.assert_array_equal(event['first_reading'],np.full(3,296.))
    assert 'coast_reading' not in event
    p.k=3;p._match_readings(np.full(3,297.))
    assert 'coast_reading' in event
    assert event['off_counterfactual_observed'] is False


def test_counterfactual_label_requires_actual_off_and_aligned_reading():
    from team_tools.pulse_realization import valid_coast_label
    e={'next_run':0,'target_change_K':0.,'coast_reading':[295.], 'coast':[295.2]}
    assert valid_coast_label(e)
    assert valid_coast_label({**e,'target_change_K':.1})  # target change does not invalidate an actual OFF outcome
    for changes in ({'next_run':1},{'coast_reading':None}):
        assert not valid_coast_label({**e,**changes})


def test_matching_observed_safe_coast_is_already_parent_off():
    from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy
    p,args,_=_toy();pulse=p._dispatch(*args)
    group,temp,low,high,load,mass,outside,water,flow,engaged=args
    first=p._predict(group,temp,mass,load,pulse)
    next_mass=mass+p.MASS_RATE*(first-mass)
    following=Team3HeatBalancePolicy._dispatch(p,group,first,low,high,load,next_mass,outside,water,flow,True)
    assert following['run']==0


def test_timeout_retains_failed_receipt_and_does_not_retry(tmp_path,monkeypatch):
    import json,subprocess
    from team_tools import pulse_realization as module
    def output(command,**kwargs):
        if command[:3]==['git','status','--porcelain']:return ''
        if command==['git','rev-parse','HEAD']:return 'b791f870548798f07abed6174e7460bbc6446d1d'
        raise AssertionError(command)
    monkeypatch.setattr(module,'source_pins',lambda: {'pyproject.toml':module.digest(module.ROOT/'pyproject.toml')})
    calls=[]
    def timeout(command,**kwargs):
        calls.append(command)
        assert 0.<kwargs['timeout']<=600.
        raise subprocess.TimeoutExpired(command,kwargs['timeout'])
    monkeypatch.setattr(module.subprocess,'check_output',output)
    monkeypatch.setattr(module.subprocess,'run',timeout)
    out=tmp_path/'study'
    assert module.run(out)==1
    r=json.loads((out/'receipt.json').read_text())
    assert r['status']=='FAILED' and 'TimeoutExpired' in r['failure']
    assert r['retries']==0 and len(calls)==1 and (out/'pins.json').exists()


@pytest.mark.parametrize('bad',[float('nan'),float('inf'),-1e9])
def test_repaired_parent_temperature_is_not_a_measured_label(bad):
    from team_tools.pulse_realization import PulseRealizationPolicy
    meta,obs,_=_layout([[1,2,3]])
    p=PulseRealizationPolicy(meta);obs[p.temp_col[0]]=bad
    assert np.isfinite(p._zone_temperatures(obs)).all()
    with pytest.raises(ValueError,match='raw temperature'):
        p.get_action(obs)
    assert p.identity_checks==0 and p.events==[]
