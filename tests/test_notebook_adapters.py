"""Compare the exact competition adapter (server stub only) to each local controller."""
import pytest
import json
import sys
from types import SimpleNamespace
from team_tools.notebooks import NOTEBOOKS, package
from team.research.nmindui_20261209.heat_forecast import Team3HeatForecastPolicy
from team.research.nmindui_20261209.recovery_mpc import Team3RecoveryPolicy
from team.research.nmindui_20261209.heated_release import Team3HeatedReleasePolicy
from test_deadline_start import morning
from team.research.nmindui_20261209.conformal_thermal_mpc import Team3ConformalThermalMPCPolicy
from team.research.nmindui_20261209.trust_decision import Team3TrustPolicy
from test_closing_step import sample, equal_actions


@pytest.mark.parametrize("version,policy", [
    ("R38", Team3HeatForecastPolicy),
    ("M46", Team3RecoveryPolicy),
    ("M50", Team3HeatedReleasePolicy),
    ("R41", Team3ConformalThermalMPCPolicy),
    ("R42", Team3TrustPolicy),
])
def test_notebook_adapter(monkeypatch, version, policy):
    raw = NOTEBOOKS[version].read_bytes()
    assert package(version) == raw
    nb = json.loads(raw)
    assert not nb['metadata']['kaggle']['isInternetEnabled']
    assert not nb['metadata']['kaggle']['isGpuEnabled']
    scope = {'DATA_ROOT': 'stub'}
    class Server:
        def __init__(self, cls):
            self.policy = cls

        def run(self, competition_data_folder):
            assert competition_data_folder == 'stub'
            scope['actual'] = self.policy

    server = SimpleNamespace(Policy=type('Policy', (), {}), SmartBuildingsInferenceServer=Server)
    monkeypatch.setitem(sys.modules, 'kaggle_evaluation',
                        SimpleNamespace(smart_buildings_inference_server=server))
    for cell in nb['cells'][2:-1]:
        exec(''.join(cell['source']), scope)
    meta, _ = sample(10)
    embedded, ref = scope['actual'](meta), policy(meta)
    for temp in (289., 300.):
        embedded.reset()
        ref.reset()
        if version == "M46":
            for tick in range(18):
                obs = morning(4.5 + tick / 12)[1]
                equal_actions(embedded.get_action(obs), ref.get_action(obs))
            assert embedded.deferred == ref.deferred > 0
        else:
            for minute in range(600, 0, -5):
                obs = sample(minute)[1]
                obs[:3] = temp
                equal_actions(embedded.get_action(obs), ref.get_action(obs))
            if version in ("R41", "R42"):
                assert embedded.coast_checks == ref.coast_checks == 2
            elif version == "R38":
                assert embedded.predictor.scores == ref.predictor.scores
                if temp == 289.:
                    assert embedded.closing_steps == ref.closing_steps == 1
        assert embedded.experiment_diagnostics() == ref.experiment_diagnostics()
        assert not embedded.stats.get('guarded_steps')
