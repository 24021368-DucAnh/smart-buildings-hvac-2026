"""Check parity between the online R40 controller and offline scoring."""
import numpy as np
from test_closing_step import sample
from team_tools.heat_trial import ExpertPolicy
from team_tools.residual_heat import replay


def test_control_and_replay_share_aligned_forecasts():
    meta,_ = sample(10)
    p = ExpertPolicy(meta)
    for _ in range(2):
        p.reset()
        trace, clock = [], []
        for minute in range(600,0,-5):
            obs = sample(minute)[1]
            obs[:3] = 289. if minute < 400 else 295.
            hour, _ = p._clock(obs)
            p.get_action(obs)
            estimate = p.debug[0]
            coil = p.applied[-2][2] if len(p.applied)>1 else np.zeros(p.nz)
            trace.append([None, estimate, None, None, coil, None])
            clock.append([hour,0,obs[p.count_col],obs[p.now_col]])
        expected = replay(dict(trace=trace,clock=clock,comfort=p.comfort), True)
        np.testing.assert_allclose(p.predictor.scores, expected[:,[0,-1,2,1]])
        assert p.closing_steps == 1 and not p.stats.get('guarded_steps')
