"""Frozen CPU research package; distinct from the M45 competition notebook."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from team_tools import build_kaggle_r04_cpu as base
from team_tools.run_nmindui_r23_fast import POLICIES, EXTRA_SOURCE

ROOT = base.ROOT
SOURCE_NAME = 'r23fast-source.zip.bin'
NOTEBOOK_NAME = 'kaggle-r23fast-cpu.ipynb'
GUIDE = ROOT/'team/R23_RUNTIME_GUIDE.md'


def make_notebook(manifest):
    helpers = base.HELPERS.replace('r04', 'r23fast').replace(
        'team_tools.run_nmindui_pressure', 'team_tools.run_nmindui_r23_fast')
    # The original shadow adds research work; this cap does not affect inference.
    helpers = helpers.replace('"1800"', '"3600"').replace('"timeout_seconds": 1800', '"timeout_seconds": 3600')
    # Preserve the baseline's strict original comfort result and parity result
    # in the portable summary as well as the raw source-bound driver report.
    before = '"source": manifest, "snapshot_sha": snapshot,'
    after = ('"source": manifest, "snapshot_sha": snapshot,\n'
             '        "runtime_validation": report.get("runtime_validation"),\n'
             '        "original_strict_comfort_rule_passed": report.get("original_strict_comfort_rule_passed"),')
    if helpers.count(before) != 1:
        raise ValueError('inherited summary template changed')
    helpers = helpers.replace(before, after)
    run = base.RUN.replace('r04', 'r23fast')
    results = base.RESULTS.replace('r04-summary', 'r23fast-summary').replace(
        'Loss R01 | Loss R04', 'Loss R04 | Loss R23Fast').replace(
        'R04 − R01', 'R23Fast − R04').replace(
        'Mean loss R01 = {means[POLICIES[0]]:.8f} | R04 =',
        'Mean loss R04 = {means[POLICIES[0]]:.8f} | R23Fast =')
    explanation = '''# R04 / R23Fast — CPU research, not a competition submission

Run full (8640 steps per arm, five declared DEV-SMALL cases) or preflight
(288 steps, workflow only). Original R23 also reads each candidate observation
to verify action/RNG identity and measure separate controller CPU/wall times.
That shadow cost is absent from M45. Preserve both comfort protocols; do not
equate passed unit tests or DEV gains with leaderboard scores or hidden timing.

CPU, Internet ON for pinned setup; attach the PRIVATE source ZIP dataset.
Download r23fast-summary.json and r23fast-results.zip. See R23_RUNTIME_GUIDE.md.
No hidden holdout, automatic submission, or change to the R04 baseline.
New runtime implementation/tooling is AI-assisted; nmindui/starter kit
Apache-2.0 attribution is retained. Human hours unknown.
'''
    embedded = (f'SOURCE_MANIFEST = {manifest!r}\nROSTER = {base.ROSTER!r}\nPOLICIES = {POLICIES!r}\n'+helpers)
    return dict(nbformat=4, nbformat_minor=5, metadata={
        'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
        'language_info': {'name': 'python'},
        'kaggle': {'accelerator': 'none', 'dataSources': [], 'isInternetEnabled': True,
                   'language': 'python', 'sourceType': 'notebook', 'isGpuEnabled': False},
        'project_provenance': manifest.copy(),
    }, cells=[base.cell('markdown', 'readme', explanation),
              base.cell('code', 'settings', base.SETTINGS), base.cell('code', 'helpers', embedded),
              base.cell('code', 'run', run), base.cell('code', 'results', results)])


def build(output):
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    base.require_clean_source(ROOT)
    extra = (*EXTRA_SOURCE, 'team_tools/build_kaggle_r23_fast_cpu.py',
             f'{base.RESEARCH_DIR}/expected_regret_fast.py')
    if base.git(ROOT, 'status', '--porcelain', '--', *extra):
        raise ValueError('commit all runtime producer/builder sources before packaging')
    source_sha = base.git(ROOT, 'rev-parse', 'HEAD').strip()
    output.mkdir(parents=True, exist_ok=False)
    source = output/SOURCE_NAME
    base.git(ROOT, '-c', 'core.autocrlf=false', '-c', 'core.eol=lf', 'archive',
             '--format=zip', f'--output={source.resolve()}', source_sha)
    policy_hashes = base.inspect_archive(source)
    with ZipFile(source) as archive:
        source_hashes = {name: hashlib.sha256(archive.read(name)).hexdigest() for name in extra}
    manifest = {
        'status': 'NOT_RUN_ON_KAGGLE', 'source_sha': source_sha,
        'source_zip': SOURCE_NAME, 'source_zip_sha256': base.sha256(source),
        'builder_sha256': base.sha256(Path(__file__)),
        'inherited_builder_sha256': base.sha256(Path(base.__file__)),
        'notebook': NOTEBOOK_NAME, 'runner_module': 'team_tools.run_nmindui_r23_fast',
        'policy_source_sha256': policy_hashes, 'runtime_source_sha256': source_hashes,
        'attribution': {'R04': 'inherited nmindui with Team 3 flow-preserving trim',
                        'R23Fast': 'Team 3 R23 MPC with AI-assisted fused rollout; original search retained',
                        'human_hours': None},
        'protocol': {'suite': 'dev_small', 'scenarios': base.ROSTER, 'policies': POLICIES,
                     'full_steps_per_arm': 8640, 'preflight_steps_per_arm': 288,
                     'workers': 1, 'threads': 1, 'retries': 0,
                     'timeout_seconds': 3600, 'max_wall_seconds': 14400},
    }
    base.write_json(output/NOTEBOOK_NAME, make_notebook(manifest))
    manifest['notebook_sha256'] = base.sha256(output/NOTEBOOK_NAME)
    base.write_json(output/'manifest.json', manifest)
    (output/GUIDE.name).write_bytes(GUIDE.read_bytes())
    with ZipFile(output/'kaggle-r23fast-cpu-delivery.zip', 'x') as archive:
        for name in (SOURCE_NAME, NOTEBOOK_NAME, 'manifest.json', GUIDE.name):
            archive.write(output/name, name)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.output), indent=2))


if __name__ == '__main__':
    main()
