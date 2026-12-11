"""Freeze R04/R18 CPU comparison without running it."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
from team_tools import build_kaggle_r04_cpu as base
from team_tools.build_kaggle_r06_cpu import _render
from team_tools.run_nmindui_r18 import POLICIES,GATE_KEYS

ROOT=base.ROOT
SOURCE_NAME='r18-source.zip.bin'
NOTEBOOK_NAME='kaggle-r18-cpu.ipynb'
DELIVERY_NAME='kaggle-r18-cpu-delivery.zip'
RUNNER_MODULE='team_tools.run_nmindui_r18'
GUIDE=ROOT/'team/R18_KAGGLE_GUIDE.md'
R18_SOURCES=('team_tools/run_nmindui_r18.py','team/evaluate_nmindui_r18.py',
             'team/research/nmindui_20261209/occupancy_rearm.py')


def make_notebook(manifest):
    helpers=_render(base.HELPERS,(
        ('"max_wall_seconds": 14400', '"max_wall_seconds": MAX_WALL_SECONDS',1),
        ('"--max-wall-seconds", "14400"', '"--max-wall-seconds", str(MAX_WALL_SECONDS)',1),
        ('kaggle-r04-snapshot','kaggle-r18-snapshot',1),
        ('kaggle-r04@example.invalid','kaggle-r18@example.invalid',1),
        ('".r04-work"','".r18-work"',1),('"r04-python"','"r18-python"',1),
        ('"team_tools.run_nmindui_pressure"',f'"{RUNNER_MODULE}"',1),
        ('r04-summary.json','r18-summary.json',2),('r04-results.zip','r18-results.zip',1),
        ('        "contract_reset_precondition": report.get("contract_reset_precondition"),\n',
         '        "contract_reset_precondition": report.get("contract_reset_precondition"),\n'
         '        "r18_contract_review_precondition": report.get("r18_contract_review_precondition"),\n',1),
        ('        and isinstance(gates, dict)\n',
         '        and isinstance(gates, dict)\n'
         +f'        and set(gates) == set({tuple(sorted(GATE_KEYS))!r})\n'
         +'        and all(type(value) is bool for value in gates.values())\n'
         +'        and report.get("status") == ("ELIGIBLE_FOR_REVIEW" if all(gates.values()) else "KEEP_R04")\n',1),
    ))
    run=_render(base.RUN,(
        ('"r04-" + uuid4().hex[:12]','"r18-" + uuid4().hex[:12]',1),
        ('("r04-summary.json", "r04-results.zip")','("r18-summary.json", "r18-results.zip")',1),
    ))
    results=_render(base.RESULTS,(
        ('"r04-summary.json"','"r18-summary.json"',1),
        ('Loss R01 | Loss R04','Loss R04 | Loss R18',1),('R04 − R01','R18 − R04',2),
        ('Mean loss R01 = {means[POLICIES[0]]:.8f} | R04 =',
         'Mean loss R04 = {means[POLICIES[0]]:.8f} | R18 =',1),
    ))
    embedded=f'SOURCE_MANIFEST = {manifest!r}\nROSTER = {base.ROSTER!r}\nPOLICIES = {POLICIES!r}\n'+helpers
    return {'nbformat':4,'nbformat_minor':5,'metadata':{
        'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},
        'language_info':{'name':'python'},'kaggle':{'accelerator':'none','isInternetEnabled':True,
            'isGpuEnabled':False,'language':'python','sourceType':'notebook','dataSources':[]},
        'project_provenance':manifest.copy()},'cells':[
        base.cell('markdown','readme','# R04/R18 occupancy rearm comparison\n\n'
            'PREPARED_NOT_KAGGLE_VERIFIED. Full execution NOT RUN; pilot evidence is manifest metadata when supplied. '
            'R04 remains baseline. R18 clears stale departure credits after a delayed return, '
            'then uses the unchanged classifier for later departures; no occupancy/comfort guarantee. '
            'CPU None, Internet ON, private Dataset with r18-source.zip.bin. '
            'MODE=preflight checks workflow; MODE=full runs five pairs at 8640 steps. '
            'Full progression requires audited Fairbanks and Atlanta pilots and remaining time. '
            'The builder default is 14400 seconds; set MAX_WALL_SECONDS=7200 or less for '
            'the deadline-bounded R18 full run. One CPU/thread, no retry. '
            'No savings, score or release approval follows from preparation.\n'),
        base.cell('code','settings',base.SETTINGS+'\n# R18 full must fit the remaining deadline budget.\nMAX_WALL_SECONDS = 14400\n'),base.cell('code','helpers',embedded),
        base.cell('code','run',run),base.cell('code','results',results)]}


def build(output, *, pilot_reference=None):
    if pilot_reference is not None:
        if not isinstance(pilot_reference, dict):raise ValueError('pilot reference must be metadata dict')
        pilot_reference=json.loads(json.dumps(pilot_reference, allow_nan=False))
    output=Path(output)
    if output.exists() or output.is_symlink():raise FileExistsError(output)
    changed=base.git(ROOT,'status','--porcelain','--untracked-files=all','--',*base.SOURCE_PATHS,*R18_SOURCES,
        'team_tools/build_kaggle_r18_cpu.py','team_tools/build_r18_milestone.py','team_tools/audit_r18_results.py',
        'team_tools/build_kaggle_r04_cpu.py','team_tools/build_kaggle_r06_cpu.py',
        'team_tools/audit_r18_pilot.py','team_tools/analyse_r07_windows.py')
    if changed:raise ValueError('clean committed numerical sources required')
    sha=base.git(ROOT,'rev-parse','HEAD').strip()
    output.mkdir(parents=True,exist_ok=False)
    source=output/SOURCE_NAME
    base.git(ROOT,'-c','core.autocrlf=false','-c','core.eol=lf','archive','--format=zip',f'--output={source.resolve()}',sha)
    policies=base.inspect_archive(source)
    with ZipFile(source) as z:
        extra={name:hashlib.sha256(z.read(name)).hexdigest() for name in R18_SOURCES}
    manifest={'status':'PREPARED_NOT_KAGGLE_VERIFIED','source_sha':sha,'source_zip':SOURCE_NAME,
        'source_zip_sha256':base.sha256(source),'builder_sha256':base.sha256(Path(__file__)),
        'inherited_builder_sha256':base.sha256(Path(base.__file__)),'notebook':NOTEBOOK_NAME,
        'runner_module':RUNNER_MODULE,'policy_source_sha256':policies,'r18_source_sha256':extra,
        'pilot_status':'NOT_RUN','dev_small_reference':{'status':'NOT_RUN','comparison':'R04/R18'},
        'attribution':{'source_repository':'https://github.com/24021368-DucAnh/smart-buildings-hvac-2026',
            'starter_kit':{'url':'https://github.com/smart-buildings-2026/starter-kit',
                'revision':'1fb75606d12e016463fbc63de704967c5b2bf9d5','license':'Apache-2.0'},
            'nmindui_url':'https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497',
            'R04':'Inherited nmindui plus Team3 reset wrapper and all-zone flow-preserving trim',
            'R18':'Clear stale departure ledger after a delayed return; unchanged classifier for later departures; no occupancy/comfort guarantee',
            'AI_assistance':'Codex assisted implementation, tests, research, packaging and docs','human_hours':None},
        'protocol':{'suite':'dev_small','scenarios':base.ROSTER,'policies':POLICIES,
            'full_steps_per_arm':8640,'preflight_steps_per_arm':288,'workers':1,'threads':1,
            'retries':0,'timeout_seconds':1800,'max_wall_seconds':14400}}
    if pilot_reference is not None:
        manifest['pilot_reference']=pilot_reference
        manifest.pop('pilot_status')
    base.write_json(output/NOTEBOOK_NAME,make_notebook(manifest))
    manifest['notebook_sha256']=base.sha256(output/NOTEBOOK_NAME)
    base.write_json(output/'manifest.json',manifest)
    (output/GUIDE.name).write_bytes(GUIDE.read_bytes())
    with ZipFile(output/DELIVERY_NAME,'x') as z:
        for name in (SOURCE_NAME,NOTEBOOK_NAME,'manifest.json',GUIDE.name):z.write(output/name,name)
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    m=build(p.parse_args().output);print(json.dumps({'source_sha':m['source_sha'],'status':m['status']}))

if __name__=='__main__':main()
