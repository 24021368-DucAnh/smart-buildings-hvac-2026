"""R39 checks on synthetic sequences independent of stored traces."""
import numpy as np
from team_tools.residual_heat import ResidualHeat, HeatExperts


def test_hold_when_stationary_or_after_gap():
    m = ResidualHeat()
    for t in range(100):
        val = m.step(t, .75, 2., 0.)
        assert val == (None if t < 12 else .75)
    assert m.step(101, .25, 2., 0.) is None
    assert len(m.history) == 1


def test_delayed_residual_matches_batch():
    m = ResidualHeat()
    s = np.random.default_rng(39).uniform(size=(135,3))
    x = []
    for t, (h, q, c) in enumerate(s):
        result = m.step(t, h, q, c)
        start = max(0, t-12)
        row = [h - s[max(0,t-lag),0] for lag in (1,3,6,12)]
        x.append(row + [(q-s[start,1])/5., c-s[start,2]])
        if t < 12:
            assert result is None
            continue
        issued = t-12
        train = [i for i in range(issued-11) if (i < 12) == (issued < 12)]
        X = np.array([x[i] for i in train]).reshape(-1,6)
        y = np.array([s[i+1:i+13,0].mean()-s[i,0] for i in train])
        beta = np.linalg.solve(X.T@X+np.eye(6), X.T@y)
        expected = np.clip(s[issued,0] + beta @ x[issued], 0., 1.)
        np.testing.assert_allclose(result, expected, atol=1e-12)


def test_mix_matches_delayed_exponential_weights():
    m = HeatExperts()
    h, p = np.random.default_rng(40).random((2, 110))
    experts = np.stack([h, p], axis=1)
    groups = 2*(np.arange(len(h)) >= 12) + (h > .5)
    for t in range(len(h)):
        result = m.step(t, h[t], p[t])
        if t < 12:
            assert result is None
            continue
        issued = t-12
        for j in (0, 1):
            loss = np.zeros(2)
            for k in range(issued-11):
                if j == 0 or groups[k] == groups[issued]:
                    loss += abs(experts[k] - h[k+1:k+13].mean())
            weights = np.exp(-10.*loss)
            np.testing.assert_allclose(result[j], np.average(experts[issued], weights=weights))
    m.step(None,0,0)
    assert len(m.pending) == 0
    assert m.step(0,.3,.7) is None
