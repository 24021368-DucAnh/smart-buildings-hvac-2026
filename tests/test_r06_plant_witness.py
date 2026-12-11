"""Constructed dispatcher hypothesis, not a rollout/score. User executes."""
import copy
import pytest
from team_tools import verify_r06_plant_witness as witness


def test_constructed_candidate_must_be_selected_by_real_full_grid_and_pass_guard():
    result, rows = witness.probe()
    assert result['status'] == 'FOUND_DISPATCHER_LEVEL', result
    assert len(rows) == 360
    assert result['guard_all_components_nonincreasing'] is True
    assert result['native_reference_matches_r04_plan'] is True
    assert result['r06_changed_native_winner'] is True
    assert result['baseline_plant']['pressure'] <= 9
    assert result['candidate_plant']['pressure'] > 9
    assert result['scope'] == 'SYNTHETIC_DISPATCHER_INPUTS_NOT_EPISODE_REACHABILITY'


def test_composition_sufficient_bound_and_off_threshold():
    base = witness.compose_plant([1000.,2000.],[285.,290.],330.)
    candidate = witness.compose_plant([900.,1900.],[284.,289.],330.)
    assert candidate['pressure'] <= base['pressure']
    assert witness.compose_plant([1.,0.],[290.,290.],330.)['pressure'] == 0


def test_bad_output_directory_is_refused_without_running_probe(tmp_path, monkeypatch):
    path = tmp_path/'existing'; path.mkdir()
    monkeypatch.setattr(witness,'probe',lambda **kw:pytest.fail('must reject existing output first'))
    with pytest.raises(FileExistsError): witness.write_probe(path)
