"""Compare the exact competition adapter (server stub only) to local R41."""
import json
import sys
from types import SimpleNamespace
from team_tools.package_thermal41 import OUTPUT, package
from team.research.nmindui_20261209.conformal_thermal_mpc import Team3ConformalThermalMPCPolicy
from test_closing_step import sample, equal_actions


def test_notebook_adapter(monkeypatch):
    raw = package()
    assert OUTPUT.read_bytes() == raw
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
    embedded, ref = scope['actual'](meta), Team3ConformalThermalMPCPolicy(meta)
    for _ in range(2):
        embedded.reset()
        ref.reset()
        for minute in range(600, 0, -5):
            obs = sample(minute)[1]
            obs[:3] = 289.
            equal_actions(embedded.get_action(obs), ref.get_action(obs))
        assert embedded.coast_checks == ref.coast_checks == 2
        assert embedded.learner.metrics() == ref.learner.metrics()
        assert not embedded.stats.get('guarded_steps')
