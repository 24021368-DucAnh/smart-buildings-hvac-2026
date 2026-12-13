"""Compare the exact competition adapter (server stub only) to local R38."""
import json
import sys
from types import SimpleNamespace
from team_tools.package_hourly import OUTPUT, package
from team.research.nmindui_20261209.heat_forecast import Team3HeatForecastPolicy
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
    embedded, ref = scope['actual'](meta), Team3HeatForecastPolicy(meta)
    for _ in range(2):
        embedded.reset()
        ref.reset()
        for minute in range(600, 0, -5):
            obs = sample(minute)[1]
            obs[:3] = 289.
            equal_actions(embedded.get_action(obs), ref.get_action(obs))
        assert embedded.closing_steps == ref.closing_steps == 1
        assert embedded.predictor.scores == ref.predictor.scores
        assert not embedded.stats.get('guarded_steps')
