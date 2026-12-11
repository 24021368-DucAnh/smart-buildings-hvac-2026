from copy import deepcopy
import pytest
from team_tools import run_nmindui_r18 as runner


def counters():
    return {'r18_flag_enabled':1,'r18_zone_count':4,'r18_decisions':288,
            'r18_rearm_events':3,'r18_discarded_departures':2,'r18_released_zone_steps':10,
            'occupancy_departures_credited':5,'occupancy_released_zone_steps':20}


def test_contract_separates_valid_rearm_from_target_activation():
    d=counters();assert runner.valid_rearm(d,288)
    for key,value in [('r18_flag_enabled',0),('r18_zone_count',0),('r18_decisions',True),
        ('r18_rearm_events',289),('r18_discarded_departures',6),('r18_released_zone_steps',21),
        ('occupancy_departures_credited',float('nan'))]:
        bad=d.copy();bad[key]=value;assert not runner.valid_rearm(bad,288),(key,value)
    d['r18_rearm_events']=d['r18_discarded_departures']=d['r18_released_zone_steps']=0
    assert runner.valid_rearm(d,288)
    d['r18_released_zone_steps']=1;assert not runner.valid_rearm(d,288)
    d['r18_rearm_events']=1;d['r18_released_zone_steps']=0
    assert runner.valid_rearm(d,288)  # Inactive is valid but cannot pass activation.


def test_full_report_does_not_count_parent_trim_or_rearm_alone_as_improvement():
    d=counters();d['r18_released_zone_steps']=0
    raw={'rows':[{'candidate':{'diagnostics':d}}],'activation_observed':True,
         'gates':dict.fromkeys(runner.GATE_KEYS,True),'status':'ELIGIBLE_FOR_REVIEW',
         'steps':288,'source_sha':'a'*40}
    result=runner._report(lambda *args:deepcopy(raw),None,None,None,None)
    assert result['gates']['activation'] is False
    assert result['gates']['occupancy_rearm_contract'] is True
    assert result['status']=='KEEP_R04'


def test_runner_profile_restores_shared_core_after_failure():
    original=runner.core.CANDIDATE
    with pytest.raises(RuntimeError):
        with runner.configured_core():
            assert runner.core.CANDIDATE==runner.CANDIDATE
            raise RuntimeError('probe')
    assert runner.core.CANDIDATE==original
