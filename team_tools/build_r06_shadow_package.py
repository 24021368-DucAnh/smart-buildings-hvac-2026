"""Package the committed shadow diagnostic; runs no policy or simulator."""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

from team_tools import build_kaggle_r04_cpu as inherited

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK_NAME = 'kaggle-r06-shadow-cpu.ipynb'
SOURCE_NAME = 'r06-shadow-source.zip.bin'
EXTRA = ('team_tools/r06_shadow.py', 'team_tools/run_r06_shadow.py',
         'team_tools/build_r06_shadow_package.py', 'team_tools/build_kaggle_r04_cpu.py',
         'team/research/nmindui_20261209/R06_WITNESS_POLICY_PINS.json',
         'team/R06_SHADOW_GUIDE.md', 'tests/test_r06_shadow.py',
         'tests/test_run_r06_shadow.py', 'tests/test_r06_shadow_packaging.py',
         'tests/test_nmindui_pressure_trim.py', 'tests/test_r06_component_guard.py',
         'team_tools/verify_r06_plant_witness.py',
         'team/research/nmindui_20261209/R06_WITNESS_VERIFIED_20261211.json',
         'team/research/nmindui_20261209/LICENSE',
         'team/research/nmindui_20261209/NOTICE',
         'team/research/nmindui_20261209/PROVENANCE.json')


def make_notebook(manifest):
    helper = inherited.HELPERS.split('\ndef load_evidence(', 1)[0]
    if 'def setup_environment' not in helper or 'def run_experiment' in helper:
        raise ValueError('inherited setup boundary changed')
    settings = '''# Start with one case, 288 steps. This is diagnosis, not a gain test.
CASE = "fairbanks"  # or "all" for the five fixed dev_small cases
STEPS = 288        # after preflight: 2016 for a 7-day diagnosis, maximum 2016
MAX_SAMPLES = 200
TIMEOUT_SECONDS = 900
MAX_WALL_SECONDS = 3600
SETUP_WALL_SECONDS = 900
'''
    run = '''from IPython.display import FileLink, display
working = Path("/kaggle/working")
workspace = working / ("r06-shadow-work-" + uuid4().hex[:12])
workspace.mkdir(exist_ok=False)
repo = workspace / "repo"
output = working / ("r06-shadow-" + uuid4().hex[:12])
failure = None
runtime = None
snapshot = None
setup_started = monotonic()
standard_subprocess = subprocess
class BoundedSetupSubprocess:
    def __getattr__(self, name):
        return getattr(standard_subprocess, name)
    def run(self, *args, **kwargs):
        remaining = SETUP_WALL_SECONDS - (monotonic()-setup_started)
        if remaining <= 0:
            raise TimeoutError("setup wall budget exhausted")
        kwargs["timeout"] = min(kwargs.get("timeout", remaining), remaining)
        return standard_subprocess.run(*args, **kwargs)
try:
    subprocess = BoundedSetupSubprocess()
    try:
        snapshot = prepare_source(Path("/kaggle/input"), repo, SOURCE_MANIFEST)
        engine, runtime = setup_environment(repo, workspace / "venv", child_env(), working / "r06-shadow-python")
        if monotonic()-setup_started > SETUP_WALL_SECONDS:
            raise TimeoutError("setup wall budget exhausted")
    finally:
        subprocess = standard_subprocess
    setup_elapsed = monotonic()-setup_started
    command = [str(engine), "-B", "-m", "team_tools.run_r06_shadow",
               "--case", str(CASE), "--steps", str(STEPS), "--max-samples", str(MAX_SAMPLES),
               "--timeout-seconds", str(TIMEOUT_SECONDS), "--max-wall-seconds", str(MAX_WALL_SECONDS),
               "--output", str(output)]
    subprocess.run(command, cwd=repo, env=child_env(), check=True, timeout=MAX_WALL_SECONDS+180)
except Exception as exc:
    failure = type(exc).__name__ + ": " + str(exc)
    print("SETUP_OR_DIAGNOSTIC_FAILED:", failure, flush=True)
finally:
    # Setup errors remain downloadable even if no runner process was launched.
    output.mkdir(exist_ok=True)
    note = {"source_manifest": SOURCE_MANIFEST, "actual_snapshot_sha": snapshot,
            "runtime": runtime, "failure": failure, "setup_budget_s": SETUP_WALL_SECONDS,
            "setup_elapsed_s": locals().get("setup_elapsed", monotonic()-setup_started)}
    (output / "kaggle-setup.json").write_text(json.dumps(note, indent=2), encoding="utf-8")
    archive = output / "r06-shadow-results.zip"
    if not archive.exists():
        with ZipFile(archive, "x", ZIP_DEFLATED) as z:
            for name in ("kaggle-setup.json", "shadow-summary.json", "source-input-pins.json"):
                if (output/name).is_file():
                    z.write(output/name, name)
    else:
        with ZipFile(archive, "a", ZIP_DEFLATED) as z:
            z.write(output / "kaggle-setup.json", "kaggle-setup.json")
    if (output / "shadow-summary.json").is_file():
        report = json.loads((output / "shadow-summary.json").read_text())
        print(report["status"], "|", output, flush=True)
        for case in report.get("cases", []):
            print(case["case"], case["status"], case.get("counts", {}), flush=True)
        display(FileLink(str((output / "shadow-summary.json").relative_to(working))))
    display(FileLink(str(archive.relative_to(working))))
if failure:
    raise RuntimeError(failure)
'''
    cells = [inherited.cell('markdown', 'shadow-guide',
        '# R06 shadow — CPU diagnosis, R04 actions\n\n'
        '**NOT RUN.** Accelerator None, Internet ON. Attach one private Dataset containing '
        '`r06-shadow-source.zip.bin` from this package. Run all cells. '
        'Start with fairbanks/288; only after successful preflight choose all/2016. '
        'Download shadow-summary.json and r06-shadow-results.zip. No leaderboard submission. '
        'Formula pump counterfactuals are not physical meters or actual boost events.\n'),
        inherited.cell('code', 'settings', settings),
        inherited.cell('code', 'manifest', 'SOURCE_MANIFEST = '+repr(manifest)+'\n'),
        inherited.cell('code', 'setup-helpers', helper), inherited.cell('code', 'run-shadow', run)]
    for cell in cells:
        if cell['cell_type'] == 'code':
            ast.parse(''.join(cell['source']))
    return {'nbformat': 4, 'nbformat_minor': 5, 'cells': cells,
            'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}}}


def source_paths():
    # Namespace-package initializers are optional in this repository. Git archive
    # rejects a literal pathspec that has no tracked match, even when imports work.
    optional = {'team/__init__.py', 'team/research/__init__.py', 'team_tools/__init__.py'}
    return tuple(name for name in ('LICENSE', 'NOTICE', *inherited.SOURCE_PATHS, *EXTRA)
                 if name not in optional or (ROOT/name).is_file())


def build(output):
    output = Path(output).resolve()
    paths = source_paths()
    dirty = inherited.git(ROOT, 'status', '--porcelain', '--untracked-files=all', '--', *paths)
    if dirty:
        raise ValueError('commit/clean source paths before packaging')
    source_sha = inherited.git(ROOT, 'rev-parse', 'HEAD').strip()
    output.mkdir(parents=True, exist_ok=False)
    source = output/SOURCE_NAME
    subprocess.run(['git', '-c', 'core.autocrlf=false', '-c', 'core.eol=lf',
                    'archive', '--format=zip', f'--output={source}', source_sha, '--', *paths],
                   cwd=ROOT, check=True)
    policy_hashes = inherited.inspect_archive(source)
    frozen = json.loads((ROOT/'team/research/nmindui_20261209/R06_WITNESS_POLICY_PINS.json').read_text())
    if any(policy_hashes.get(name) != sha for name, sha in frozen['canonical_lf_sha256'].items()):
        raise ValueError('archived controller differs from frozen pins')
    manifest = {'schema': 'r06-shadow-package-v1', 'status': 'NOT_RUN',
        'source_sha': source_sha, 'source_zip': SOURCE_NAME,
        'source_zip_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'policy_source_sha256': policy_hashes,
        'setup_helper_canonical_lf_sha256': hashlib.sha256((ROOT/'team_tools/build_kaggle_r04_cpu.py')
            .read_bytes().replace(b'\r\n', b'\n')).hexdigest(),
        'attribution': {'starter_kit': 'https://github.com/smart-buildings-2026/starter-kit',
            'starter_kit_revision': '1fb75606d12e016463fbc63de704967c5b2bf9d5',
            'nmindui': 'https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497',
            'license': 'Apache-2.0', 'AI_assistance': 'Codex assisted shadow tooling/tests/docs/packaging',
            'human_hours': None},
        'purpose': 'diagnosis only; unchanged R04 actions; no gain or leaderboard notebook'}
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    (output/NOTEBOOK_NAME).write_text(json.dumps(make_notebook(manifest), indent=1)+'\n', encoding='utf-8')
    shutil_guide = ROOT/'team/R06_SHADOW_GUIDE.md'
    (output/'README.md').write_bytes(shutil_guide.read_bytes())
    with ZipFile(output/'r06-shadow-delivery.zip', 'x', ZIP_DEFLATED) as archive:
        for name in (SOURCE_NAME, NOTEBOOK_NAME, 'manifest.json', 'README.md'):
            archive.write(output/name, name)
    print('PACKAGED_NOT_RUN | '+str(output/'r06-shadow-delivery.zip'))
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    build(p.parse_args().output)


if __name__ == '__main__':
    main()
