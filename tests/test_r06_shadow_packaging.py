"""Static delivery contracts; no install, inference or Kaggle run."""
import ast
import json
from team_tools.build_r06_shadow_package import make_notebook, NOTEBOOK_NAME, EXTRA


def test_notebook_is_diagnostic_only_and_uses_bounded_runner():
    manifest = {'source_zip': 'r06-shadow-source.zip.bin', 'source_zip_sha256': 'a'*64,
                'source_sha': 'b'*40}
    notebook = make_notebook(manifest)
    assert NOTEBOOK_NAME.endswith('.ipynb')
    assert notebook['nbformat'] == 4
    code = '\n'.join(''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code')
    for cell in notebook['cells']:
        if cell['cell_type']=='code':
            ast.parse(''.join(cell['source']))
    assert 'team_tools.run_r06_shadow' in code
    assert 'r06-shadow-results.zip' in code
    assert 'run_nmindui_r06' not in code
    assert 'score_leaderboard' not in code
    assert 'uv' in code  # existing ensurepip-independent setup
    assert '--case' in code and '--steps' in code
    assert 'BoundedSetupSubprocess' in code and 'kwargs["timeout"]' in code
    assert 'actual_snapshot_sha' in code and 'setup_elapsed_s' in code


def test_packaged_regression_dependencies_and_inherited_notices_are_present():
    assert {'team_tools/verify_r06_plant_witness.py',
            'team/research/nmindui_20261209/R06_WITNESS_VERIFIED_20261211.json',
            'team/research/nmindui_20261209/PROVENANCE.json',
            'team/research/nmindui_20261209/LICENSE',
            'team/research/nmindui_20261209/NOTICE'} <= set(EXTRA)


def test_namespace_initializers_are_optional_archive_paths(tmp_path):
    from unittest.mock import patch
    from team_tools.build_r06_shadow_package import source_paths
    with patch('team_tools.build_r06_shadow_package.ROOT', tmp_path):
        paths = source_paths()
    assert 'team/__init__.py' not in paths
    assert 'team/research/__init__.py' not in paths
    assert 'team_tools/__init__.py' not in paths
    assert set(EXTRA) <= set(paths)
