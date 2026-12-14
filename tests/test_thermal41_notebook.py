"""Compare the exact competition adapter (server stub only) to local R41 and R42."""
import pytest
import json
import sys
from types import SimpleNamespace
from team_tools.package_thermal41 import OUTPUT, OUTPUT42, package
from team.research.nmindui_20261209.conformal_thermal_mpc import Team3ConformalThermalMPCPolicy
from team.research.nmindui_20261209.trust_decision import Team3TrustPolicy
from test_closing_step import sample, equal_actions


@pytest.mark.parametrize("version,path,policy", [
    ("R41", OUTPUT, Team3ConformalThermalMPCPolicy),
    ("R42", OUTPUT42, Team3TrustPolicy),
])
def test_notebook_adapter(monkeypatch, version, path, policy):
    raw = package(version)
    assert path.read_bytes() == raw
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
        for minute in range(600, 0, -5):
            obs = sample(minute)[1]
            obs[:3] = temp
            equal_actions(embedded.get_action(obs), ref.get_action(obs))
        assert embedded.coast_checks == ref.coast_checks == 2
        assert embedded.experiment_diagnostics() == ref.experiment_diagnostics()
        assert not embedded.stats.get('guarded_steps')
