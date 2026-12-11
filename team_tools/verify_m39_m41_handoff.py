"""Read-only check of the published notebooks and the optional private evidence ZIP."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_SHA = 'd40e693b94992318222a486132a72bf7c1d9e4242a0182c724ec631e574b6361'
ARMS = {
    'split-fairbanks-01': ('neither', 'observer', 'decision', 'both'),
    'split-atlanta-01': ('neither', 'observer'),
    'dual-fairbanks-01': ('sense_only', 'plan_only'),
    'm41-fairbanks-01': ('upper_check',),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_notebooks():
    folder = ROOT / 'team/submission/experimental'
    manifests = sorted(p for m in (39, 40, 41) for p in folder.glob(f'TEAM3_M{m}_*/manifest.json'))
    if len(manifests) != 5:
        raise ValueError('Expected five versioned notebook manifests')
    for path in manifests:
        manifest = json.loads(path.read_bytes())
        raw = (path.parent / manifest['notebook']).read_bytes()
        cells = [c for c in json.loads(raw)['cells'] if c['cell_type'] == 'code']
        control = [ ''.join(c['source']) for c in cells ]
        encoded = (json.dumps(control, indent=2, ensure_ascii=False) + '\n').encode()
        if digest(raw) != manifest['notebook_sha256'] or digest(encoded) != manifest['control_sha256']:
            raise ValueError(f'Notebook or control hash mismatch in {path.parent.name}')
        if any(c.get('outputs') for c in cells):
            raise ValueError(f'Unexpected notebook output in {path.parent.name}')
        print(path.parent.name, digest(encoded))


def verify_archive(path):
    if digest(path.read_bytes()) != ARCHIVE_SHA:
        raise ValueError('Incorrect evidence ZIP')
    with ZipFile(path) as archive:
        for name, expected in json.loads(archive.read('SHA256.json')).items():
            if digest(archive.read(name)) != expected:
                raise ValueError(name)
        for run, arms in ARMS.items():
            name = 'reconciliation.json' if run == 'split-fairbanks-01' else 'receipt.json'
            receipt = json.loads(archive.read(f'{run}/{name}'))
            if receipt['status'] not in ('COMPLETE', 'RECONCILED_COMPLETE'):
                raise ValueError(run)
            for arm in arms:
                prefix = f'{run}/{arm}/'
                filename, = (n for n in archive.namelist() if n.startswith(prefix) and n.endswith('/reward_components.csv'))
                rows = list(csv.DictReader(io.StringIO(archive.read(filename).decode())))
                if len(rows) != 2016 or receipt['children'][arm]['guards'] != 0:
                    raise ValueError(prefix)
                expected = receipt['metrics'][arm]
                weights = expected['weights']
                for key, column, factor in (
                    ('loss', 'agent_reward', -1),
                    ('weighted_comfort', 'normalized_productivity_regret', -weights[0]/sum(weights)),
                    ('weighted_cost', 'normalized_energy_cost', weights[1]/sum(weights)),
                    ('weighted_carbon', 'normalized_carbon_emission', weights[2]/sum(weights)),
                ):
                    actual = factor * math.fsum(float(row[column]) for row in rows) / len(rows)
                    if not math.isclose(actual, expected[key], abs_tol=1e-13, rel_tol=0):
                        raise ValueError(f'{prefix} {key}')
                print(run, arm, f"loss={expected['loss']:.12f}")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path, nargs='?')
    args = parser.parse_args()
    verify_notebooks()
    if args.archive:
        verify_archive(args.archive)
