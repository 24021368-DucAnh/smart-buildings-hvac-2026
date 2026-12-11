from copy import deepcopy
import hashlib
from pathlib import Path
import pytest
from team_tools import audit_r18_pilot as audit
from team_tools.run_r06_shadow import stage_scenario, digest


def archive():
    files={p:b'pass\n' for p in (
        'smart_buildings/a.py','team/policy/a.py',
        'team/research/nmindui_20261209/occupancy_rearm.py',*audit.BASE_SOURCE)}
    files['team_tools/run_r18_pilot.py']=b"EXTRA=('team_tools/run_r18_pilot.py','team_tools/accounting.py')\n"
    files['team_tools/accounting.py']=b'pass\n'
    return files


def test_source_inventory_rejects_omission_and_alternate_controller(tmp_path):
    files=archive();pins={p:hashlib.sha256(v).hexdigest() for p,v in files.items()}
    for p,v in files.items():
        target=tmp_path/p;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(v)
    audit.verify_source_inventory(pins,files,tmp_path)
    missing=pins.copy();missing.pop('team/research/nmindui_20261209/occupancy_rearm.py')
    with pytest.raises(ValueError,match='inventory'):audit.verify_source_inventory(missing,files,tmp_path)
    changed=files.copy();changed['team/research/nmindui_20261209/occupancy_rearm.py']=b'changed\n'
    with pytest.raises(ValueError,match='commit'):audit.verify_source_inventory(pins,changed,tmp_path)
    extra=pins.copy();extra['ignored.py']='0'*64
    with pytest.raises(ValueError,match='inventory'):audit.verify_source_inventory(extra,files,tmp_path)


def test_expected_sha_is_required_independent_anchor():
    with pytest.raises(ValueError,match='expected source'):
        audit.validate_source_sha('a'*40,'b'*40)
    audit.validate_source_sha('a'*40,'a'*40)


def fixture(tmp_path):
    root=tmp_path/'repo';pilot=tmp_path/'pilot';case='building_train_1/fairbanks_1'
    origin=root/'smart_buildings/training_scenarios'/case;origin.mkdir(parents=True)
    for name in ('config.yaml','floor_plan.npy','zone_map.npy'):(origin/name).write_bytes(name.encode())
    (root/'weather.csv').write_bytes(b'weather\n')
    (origin/'config.gin').write_text('weather_csv_path = "weather.csv"\n'
        f'floor_plan_filepath = "smart_buildings/training_scenarios/{case}/floor_plan.npy"\n'
        f'zone_map_filepath = "smart_buildings/training_scenarios/{case}/zone_map.npy"\n'
        'metrics_path = "metrics"\n')
    inputs=stage_scenario(root,case,pilot/'staged'/case)
    staged={p.relative_to(pilot).as_posix():digest(p) for p in (pilot/'staged').rglob('*') if p.is_file()}
    return root,pilot,case,{'inputs':inputs,'staged':staged}


def test_exact_input_inventory_and_staged_copy_binding(tmp_path):
    root,pilot,case,pin=fixture(tmp_path);audit.verify_input_inventory(pin,root,pilot,case)
    for kind in ('inputs','staged'):
        bad=deepcopy(pin);bad[kind].pop(next(k for k in bad[kind] if 'weather' in k))
        with pytest.raises(ValueError,match='inventory'):audit.verify_input_inventory(bad,root,pilot,case)
    weather=pilot/'staged'/case/'weather.csv';weather.write_bytes(b'changed\n')
    pin['staged'][weather.relative_to(pilot).as_posix()]=digest(weather)
    with pytest.raises(ValueError,match='copy'):audit.verify_input_inventory(pin,root,pilot,case)


def test_staged_gin_must_be_exact_rewrite_even_with_refreshed_digest(tmp_path):
    root,pilot,case,pin=fixture(tmp_path);gin=pilot/'staged'/case/'config.gin'
    gin.write_text(gin.read_text()+'# unaccounted change\n')
    pin['staged'][gin.relative_to(pilot).as_posix()]=digest(gin)
    with pytest.raises(ValueError,match='rewrite'):audit.verify_input_inventory(pin,root,pilot,case)


def test_receipt_requires_successful_completed_expected_steps():
    child=dict(status='PILOT_ARM_COMPLETE',failure='hidden',steps=2016,guarded_action_steps=0,
               diagnostics={},wall_s=1.,process_cpu_s=1.)
    with pytest.raises(ValueError):audit.reconcile_child_receipt(child,child,2016)
    child['failure']=None;child['steps']=288
    with pytest.raises(ValueError):audit.reconcile_child_receipt(child,child,2016)


def test_predeclared_warm_screen_cannot_hide_primary_gain_or_activation_failure():
    gates={'relative_gain_at_least_0p1pct':False,'target_activation':False,
           'total_loss_regression':True,'comfort_regression':True}
    assert audit.pilot_decision(gates,audit.CASES['fairbanks']).startswith('STOP_')
    assert audit.pilot_decision(gates,audit.CASES['atlanta'])=='PROMISING_PILOT_NEEDS_FULL'
    gates['comfort_regression']=False
    assert audit.pilot_decision(gates,audit.CASES['atlanta']).startswith('STOP_')


def test_workflow_preflight_cannot_authorize_full_even_when_all_numeric_gates_pass():
    gates={k:True for k in ('relative_gain_at_least_0p1pct','target_activation',
                          'total_loss_regression','comfort_regression')}
    assert audit.pilot_decision(gates,audit.CASES['fairbanks'],288)=='PREFLIGHT_ONLY'
    assert audit.pilot_decision(gates,audit.CASES['fairbanks'],2016)=='PROMISING_PILOT_NEEDS_FULL'
