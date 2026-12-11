"""Freeze R04/R10 CPU comparison without running it."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
from team_tools import build_kaggle_r04_cpu as base
from team_tools.build_kaggle_r06_cpu import _render
from team_tools.run_nmindui_r10 import POLICIES,GATE_KEYS

ROOT=base.ROOT
SOURCE_NAME='r10-source.zip.bin'
NOTEBOOK_NAME='kaggle-r10-cpu.ipynb'
DELIVERY_NAME='kaggle-r10-cpu-delivery.zip'
RUNNER_MODULE='team_tools.run_nmindui_r10'
GUIDE=ROOT/'team/R10_KAGGLE_GUIDE.md'
R10_SOURCES=('team_tools/run_nmindui_r10.py','team/evaluate_nmindui_r10.py',
             'team/research/nmindui_20261209/mass_prestart.py')


def make_notebook(manifest):
    helpers=_render(base.HELPERS,(
        ('kaggle-r04-snapshot','kaggle-r10-snapshot',1),
        ('kaggle-r04@example.invalid','kaggle-r10@example.invalid',1),
        ('".r04-work"','".r10-work"',1),('"r04-python"','"r10-python"',1),
        ('"team_tools.run_nmindui_pressure"',f'"{RUNNER_MODULE}"',1),
        ('r04-summary.json','r10-summary.json',2),('r04-results.zip','r10-results.zip',1),
        ('        "contract_reset_precondition": report.get("contract_reset_precondition"),\n',
         '        "contract_reset_precondition": report.get("contract_reset_precondition"),\n'
         '        "r10_contract_review_precondition": report.get("r10_contract_review_precondition"),\n',1),
        ('        and isinstance(gates, dict)\n',
         '        and isinstance(gates, dict)\n'
         +f'        and set(gates) == set({tuple(sorted(GATE_KEYS))!r})\n'
         +'        and all(type(value) is bool for value in gates.values())\n'
         +'        and report.get("status") == ("ELIGIBLE_FOR_REVIEW" if all(gates.values()) else "KEEP_R04")\n',1),
    ))
    run=_render(base.RUN,(
        ('"r04-" + uuid4().hex[:12]','"r10-" + uuid4().hex[:12]',1),
        ('("r04-summary.json", "r04-results.zip")','("r10-summary.json", "r10-results.zip")',1),
    ))
    results=_render(base.RESULTS,(
        ('"r04-summary.json"','"r10-summary.json"',1),
        ('Loss R01 | Loss R04','Loss R04 | Loss R10',1),('R04 − R01','R10 − R04',2),
        ('Mean loss R01 = {means[POLICIES[0]]:.8f} | R04 =',
         'Mean loss R04 = {means[POLICIES[0]]:.8f} | R10 =',1),
    ))
    embedded=f'SOURCE_MANIFEST = {manifest!r}\nROSTER = {base.ROSTER!r}\nPOLICIES = {POLICIES!r}\n'+helpers
    return {'nbformat':4,'nbformat_minor':5,'metadata':{
        'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},
        'language_info':{'name':'python'},'kaggle':{'accelerator':'none','isInternetEnabled':True,
            'isGpuEnabled':False,'language':'python','sourceType':'notebook','dataSources':[]},
        'project_provenance':manifest.copy()},'cells':[
        base.cell('markdown','readme','# R04/R10 zonal-prestart comparison\n\nNOT RUN. R04 remains baseline. '
            'R10 changes scheduled prestart heating targets at the same state; future trajectory may differ. '
            'CPU None, Internet ON, private Dataset with r10-source.zip.bin. '
            'MODE=preflight checks workflow; MODE=full runs five pairs at8640steps. '
            'No savings or release approval until full audit.\n'),
        base.cell('code','settings',base.SETTINGS),base.cell('code','helpers',embedded),
        base.cell('code','run',run),base.cell('code','results',results)]}


def build(output):
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    changed=base.git(ROOT,'status','--porcelain','--untracked-files=all','--',*base.SOURCE_PATHS,*R10_SOURCES,
        'team_tools/build_kaggle_r10_cpu.py','team_tools/build_r10_milestone.py','team_tools/audit_r10_results.py',
        'team_tools/build_kaggle_r04_cpu.py','team_tools/build_kaggle_r06_cpu.py')
    if changed:raise ValueError('clean committed numerical sources required')
    sha=base.git(ROOT,'rev-parse','HEAD').strip()
    output.mkdir(parents=True,exist_ok=False)
    source=output/SOURCE_NAME
    base.git(ROOT,'-c','core.autocrlf=false','-c','core.eol=lf','archive','--format=zip',f'--output={source.resolve()}',sha)
    policies=base.inspect_archive(source)
    with ZipFile(source) as z:
        extra={name:hashlib.sha256(z.read(name)).hexdigest() for name in R10_SOURCES}
    manifest={'status':'NOT_RUN_ON_KAGGLE','source_sha':sha,'source_zip':SOURCE_NAME,
        'source_zip_sha256':base.sha256(source),'builder_sha256':base.sha256(Path(__file__)),
        'inherited_builder_sha256':base.sha256(Path(base.__file__)),'notebook':NOTEBOOK_NAME,
        'runner_module':RUNNER_MODULE,'policy_source_sha256':policies,'r10_source_sha256':extra,
        'attribution':{'source_repository':'https://github.com/24021368-DucAnh/smart-buildings-hvac-2026',
            'starter_kit':{'url':'https://github.com/smart-buildings-2026/starter-kit',
                'revision':'1fb75606d12e016463fbc63de704967c5b2bf9d5','license':'Apache-2.0'},
            'nmindui_url':'https://www.kaggle.com/code/nmindui/smartbuildingbynmindui?scriptVersionId=376604497',
            'R04':'Inherited nmindui plus Team3 reset wrapper and all-zone flow-preserving trim',
            'R10':'Team3 mass-aware heating prestart; no energy or comfort guarantee',
            'AI_assistance':'Codex assisted implementation, tests, research, packaging and docs','human_hours':None},
        'protocol':{'suite':'dev_small','scenarios':base.ROSTER,'policies':POLICIES,
            'full_steps_per_arm':8640,'preflight_steps_per_arm':288,'workers':1,'threads':1,
            'retries':0,'timeout_seconds':1800,'max_wall_seconds':14400}}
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
