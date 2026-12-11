import numpy as np
from test_nmindui_pressure_trim import _layout
from team.research.nmindui_20261209.departure_consensus import Team3DepartureConsensusPolicy, minimum_departures
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy


def infer(scores, moved, cap=None):
    remaining = np.array(cap if cap is not None else [2]*len(scores))
    return minimum_departures(np.array(scores), remaining, moved, .45, (.62,1.50), .42)


def test_ambiguity_only_credits_proven_component():
    np.testing.assert_array_equal(infer([1.,.51,.55,0.],2),[1,0,0,0])
    np.testing.assert_array_equal(infer([1.,.51,.55,0.],3),[1,1,1,0])
    assert infer([1.,.51,.55],4) is None
    assert infer([1.54,.1],2) is None
    assert infer([1.,.51],1,[0,1]) is None


def test_off_reset_identity():
    meta,obs,_=_layout([[1,2,3]])
    p=Team3DepartureConsensusPolicy(meta,consensus_enabled=False)
    b=Team3FlowPreservingPressurePolicy(meta)
    for _ in range(2):
        for i in range(30):
            a,original=p.get_action(obs),b.get_action(obs)
            for k in a:np.testing.assert_array_equal(a[k],original[k])
        p.reset();b.reset()
        assert p.new_releases==p.partial_events==p.partial_credits==0
