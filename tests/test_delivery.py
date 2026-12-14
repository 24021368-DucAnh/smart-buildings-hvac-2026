"""Check each shipped file against its original ordered cells and Python sources."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def test_only_r38_is_submitted():
    assert [p.name for p in (ROOT / 'notebook').glob('*.ipynb')] == ['Team3_R38_HourlyHeat.ipynb']


@pytest.mark.parametrize('folder,pattern,expected,policy', [
    ('notebook', '*R38*', 'e2bee26a45baa67bedd4b948c43d2d2e02f217ae5f5f5bd198f82d11d2a269f0', 'Team3HeatForecastPolicy'),
    ('research_notebooks', '*M46*', 'da1eeb0fc4cef271b87a8e90ae8e00660e7c049b1d66a9bd4023ed829f8fe4fe', 'Team3RecoveryPolicy'),
    ('research_notebooks', '*M50*', '52d12356384fa17dbea8fc1a0a2707cf4927f2438f7cc0240268f8ac3a7a59fd', 'Team3HeatedReleasePolicy'),
    ('research_notebooks', '*R41*', 'f1c19a1f90ddd7d4d006c2a4bb6dc0063a18148312f9fcf7063588a6f9d9ad92', 'Team3ConformalThermalMPCPolicy'),
    ('research_notebooks', '*R42*', '8a4da293e78bc12595eefbf436628e7f72d0fb0816f7afbb9fca7036455e0cee', 'Team3TrustPolicy'),
])
def test_source_identity(folder, pattern, expected, policy):
    path, = (ROOT / folder).glob(pattern + '.ipynb')
    raw = path.read_bytes()
    assert sha(raw) == expected
    nb = json.loads(raw)
    manifest = nb['metadata']['team3']
    assert (path.name, policy) == (manifest['notebook'], manifest['selected_policy'])
    cells = [cell for cell in nb['cells'] if cell['cell_type'] == 'code']
    code = [''.join(c['source']) for c in cells]
    serialized = json.dumps(code, ensure_ascii=False, indent=2) + '\n'
    assert sha(serialized.encode()) == manifest['control_sha256']
    assert f'class SubmissionPolicy({policy},' in code[-1]
    for cell, spec in zip(cells[1:-1], manifest['sources'], strict=True):
        assert cell['id'] == spec['cell_id']
        source = (ROOT / spec['path']).read_text(encoding='utf-8')
        assert sha(source.encode()) == spec['canonical_original_sha256']
        lines = source.splitlines(keepends=True)
        for statement in spec['removed_imports']:
            assert statement.startswith('from .')
            lines.remove(statement + '\n')
        embedded = ''.join(cell['source'])
        assert ''.join(lines) == embedded
        assert sha(embedded.encode()) == spec['embedded_sha256']


def evidence(name):
    return json.loads((ROOT / 'evidence' / (name + '.json')).read_bytes())


@pytest.mark.parametrize('name', ['R04_VERIFIED_RESULTS', 'R05_RESULTS'])
def test_early_measurements(name):
    from statistics import mean
    from team_tools.run_nmindui_pressure import ROSTER

    report = evidence(name)
    assert report['status'] == 'VERIFIED' and report['verified_arms'] == 10
    assert tuple(c['scenario'] for c in report['cases']) == ROSTER
    means = []
    for arm in ('baseline', 'candidate'):
        rows = [c[arm] for c in report['cases']]
        assert all(abs(row['loss'] + row['total_reward']/8640) < 1e-12 for row in rows)
        means.append(mean(row['loss'] for row in rows))
    assert sorted(means) == pytest.approx(sorted(report['mean']['loss'].values()), abs=1e-12)
    assert 1-means[1]/means[0] == pytest.approx(report['mean']['relative_mean_loss_reduction'], abs=1e-12)


def test_historical_r27_and_r30_shared_measurements():
    from team_tools import run_r27_comparison as trial

    early, later = evidence('R27_COMPARISON'), evidence('R30_COMPARISON')
    config = (ROOT/'configs/benchmark_manifest.yaml').read_text(encoding='utf-8')
    # Both historical runs hashed CRLF bytes before the Git checkout normalized them.
    assert sha(config.replace('\n', '\r\n').encode()) == early['manifest_sha256'] == later['manifest_sha256']
    rows = {(case, p): row for case, arms in early['metrics'].items() for p, row in arms.items()}
    assert len(rows) == 15
    assert all(abs(r['loss'] + r['total_reward']/8640) < 1e-12 for r in rows.values())
    assert [trial.contrast(rows, p) for p in (trial.R04, trial.R20)] == early['contrasts']
    for case in trial.core.ROSTER:
        for policy in (trial.R04, trial.R20):
            hashes = []
            for report in (early, later):
                key = report['metrics'][case][policy]['experiment_id']
                hashes.append(report['pins'][key]['measured_components_sha256'])
            assert hashes[0] == hashes[1] and len(hashes[0]) == 64


def test_r41_supplementary_runs():
    from statistics import mean
    from team_tools.audit_thermal41 import pool

    report = evidence('R41_RESULTS')
    cases = report['cases']
    for arm, loss in report['mean_loss'].items():
        assert mean(c['arms'][arm]['values'][0] for c in cases) == loss
    assert pool([c['arms']['R41']['forecast'] for c in cases]) == report['forecast']
    phoenix = evidence('R41_PHOENIX')
    by_case = {c['case']: c['arms'] for c in cases}
    assert phoenix['actions'] == by_case[phoenix['case']]['R41']['actions']
    assert phoenix['physics_actions'] == by_case[phoenix['case']]['PHYS']['actions']
    for case, variants in evidence('R41_COOLING').items():
        assert set(variants) == {'no_residual', 'no_quantile', 'neither'}
        for variant in variants.values():
            assert variant['steps'] == 8640 and variant['guarded'] == 0
            original = by_case[case]['R41']['values']
            assert [a-b for a,b in zip(original, variant['values'], strict=True)] == variant['R41_minus']
