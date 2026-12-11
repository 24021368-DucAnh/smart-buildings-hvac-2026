"""No real evaluator is started by these runner unit checks."""
import json
import subprocess
from pathlib import Path
from unittest.mock import patch
import pytest
from team_tools.run_r06_shadow import parser, run, stage_scenario


@pytest.mark.parametrize('args', [
    ['--steps', '0'], ['--steps', '8640'], ['--case', 'holdout'],
    ['--max-samples', '1001'], ['--top-k', '0'], ['--timeout-seconds', '1801'],
])
def test_bounds_fail_before_launch(args):
    with pytest.raises(SystemExit):
        parser().parse_args(['--output', 'unused-output', *args])


def test_existing_output_rejected_before_launch(tmp_path):
    args = parser().parse_args(['--output', str(tmp_path)])
    with patch('subprocess.run') as child:
        with pytest.raises(FileExistsError):
            run(args)
    child.assert_not_called()


def test_missing_source_assets_leave_failure_receipt_and_zip(tmp_path):
    output = tmp_path/'new'
    args = parser().parse_args(['--output', str(output)])
    with patch('team_tools.run_r06_shadow.stage_scenario', side_effect=FileNotFoundError('missing')):
        assert run(args) == 2
    assert json.loads((output/'shadow-summary.json').read_text())['status'] == 'FAILED'
    assert (output/'r06-shadow-results.zip').is_file()


def test_staging_never_writes_into_original_scenario(tmp_path):
    root = tmp_path/'repo'
    source = root/'smart_buildings/training_scenarios/building_train_1/fairbanks_1'
    source.mkdir(parents=True)
    weather = root/'weather.csv'
    weather.write_text('x')
    for name in ('floor_plan.npy','zone_map.npy','config.yaml'):
        (source/name).write_bytes(b'fixture')
    text = ('weather_csv_path = "weather.csv"\n'
            'floor_plan_filepath = "smart_buildings/training_scenarios/building_train_1/fairbanks_1/floor_plan.npy"\n'
            'zone_map_filepath = "smart_buildings/training_scenarios/building_train_1/fairbanks_1/zone_map.npy"\n')
    (source/'config.gin').write_text(text)
    destination = tmp_path/'staged'
    pins = stage_scenario(root, 'building_train_1/fairbanks_1', destination)
    assert (source/'config.gin').read_text() == text
    assert not (source/'building_meta_data.json').exists()
    assert 'weather.csv' in pins
    assert str(destination.resolve()).replace('\\','/') in (destination/'config.gin').read_text()


@pytest.mark.parametrize('failure', ['timeout', 'nonzero', 'missing_receipt', 'malformed_receipt'])
def test_failed_attempt_always_has_parent_receipt_and_downloadable_log(tmp_path, failure):
    output = tmp_path/'run'
    args = parser().parse_args(['--output', str(output)])
    def fake_run(command, **kwargs):
        if command[:2] == ['git', 'rev-parse']:
            return subprocess.CompletedProcess(command, 0, stdout='a'*40)
        if failure == 'timeout':
            raise subprocess.TimeoutExpired(command, 1)
        if failure == 'malformed_receipt':
            (output/'fairbanks/shadow-case.json').write_text('{bad json')
        return subprocess.CompletedProcess(command, 7 if failure=='nonzero' else 0)
    with patch('team_tools.run_r06_shadow.source_pin', return_value={}), \
         patch('team_tools.run_r06_shadow.stage_scenario', return_value={}), \
         patch('subprocess.run', side_effect=fake_run):
        assert run(args) == 2
    summary = json.loads((output/'shadow-summary.json').read_text())
    assert len(summary['cases']) == 1
    expected = 'TIMED_OUT' if failure=='timeout' else 'FAILED'
    assert summary['cases'][0]['status'] == summary['status'] == expected
    receipt = json.loads((output/'fairbanks/case-receipt.json').read_text())
    assert receipt['status'] == expected and receipt['attempt_wall_s'] >= 0
    from zipfile import ZipFile
    with ZipFile(output/'r06-shadow-results.zip') as archive:
        assert 'fairbanks/case-receipt.json' in archive.namelist()
        assert 'fairbanks/evaluator.log' in archive.namelist()
