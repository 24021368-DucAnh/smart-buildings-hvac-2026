"""Prepare a self-contained R09 competition notebook, never upload or run it."""
import argparse
import ast
import json
from pathlib import Path
from team_tools import build_r06_milestone as base

ROOT=base.ROOT
POLICY_SOURCES=(*base.POLICY_SOURCES,('r09-zonal-prestart','zonal_prestart.py',
    'from .pressure_trim import Team3FlowPreservingPressurePolicy'))


def build(output,*,milestone='R09_M19_20261211',pilot_reference=None):
    import re
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',milestone):raise ValueError('invalid milestone')
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    template_raw=(ROOT/base.TEMPLATE).read_bytes();template=json.loads(template_raw)
    bootstrap=base._template_code(template,1,base.BOOTSTRAP_SHA256)
    adapter=base._template_code(template,4,base.ADAPTER_SHA256)
    old='class SubmissionPolicy(Team3HeatBalancePolicy,'
    if adapter.count(old)!=1:raise ValueError('unexpected pinned adapter')
    adapter=adapter.replace(old,'class SubmissionPolicy(Team3ZonalPrestartPolicy,',1)
    cells=[base._cell('code','bootstrap',bootstrap)];records=[]
    for cell_id,name,removed in POLICY_SOURCES:
        text,record=base._embed_policy(base.SOURCE/name,removed)
        record['cell_id']=cell_id;records.append(record)
        cells.append(base._cell('code',cell_id,text))
    provenance=json.loads((ROOT/base.SOURCE/'PROVENANCE.json').read_text(encoding='utf-8'))
    if records[0]['embedded_sha256']!=provenance['upstream_source_sha256']:
        raise ValueError('upstream source mismatch')
    cells.append(base._cell('code','official-server',adapter))
    texts=[''.join(c['source']) for c in cells]
    control_hash=base._sha256(base._json_bytes(texts))
    head,dirty=base._source_revision(POLICY_SOURCES)
    if dirty:raise ValueError('commit numerical sources before submission packaging')
    notebook_name=f'Team3_{milestone}.ipynb'
    manifest={'milestone':milestone,'status':('RESEARCH_ONLY_PILOT_REJECTED' if pilot_reference and str(pilot_reference.get('decision','')).startswith('STOP_') else 'PREPARED_NOT_KAGGLE_VERIFIED'),'notebook':notebook_name,
        'selected_policy':'Team3ZonalPrestartPolicy','control_sha256':control_hash,
        'control_sha256_scope':'Ordered executable cell texts as canonical JSON using inherited builder serializer',
        'source_git_head':head,'numerical_source_dirty':dirty,'sources':records,
        'builder_sha256':base._sha256(Path(__file__).read_bytes()),
        'upstream':provenance,'dev_small_reference':{'status':'NOT_RUN','comparison':'R04/R09'},
        'pilot_reference':pilot_reference,'kaggle_score':None,'attribution':{'R04':'Inherited nmindui plus Team3 wrapper and all-zone trim',
            'R09':'Zone-specific heating prestart using inherited lead formula and current zone gaps',
            'AI_assistance':'Codex implementation/tests/research/tooling/docs','human_hours':None}}
    explanation=f'''# Team 3 — {milestone}

**PREPARED_NOT_KAGGLE_VERIFIED; R09 full comparison NOT RUN.**
Experimental policy Team3ZonalPrestartPolicy. R04 remains the release baseline.
R09 changes only the prestart heating targets at the same state; future trajectories
can differ. Delayed heating can worsen morning recovery; total cost/carbon/comfort improvement is unproven.

Control SHA256 `{control_hash}`. Sources inherit nmindui revision376604497,
Apache-2.0, and Team3 R04 airflow trim. Codex assisted implementation and delivery;
human hours unknown. Attach official competition data; CPU, Internet OFF.
Save & Run All, inspect server log; submit manually only if the team chooses.
No Kaggle score or return gain has been established for this notebook.
'''
    if manifest['status']=='RESEARCH_ONLY_PILOT_REJECTED':
        explanation='**PILOT REJECTED — NOT RECOMMENDED FOR SUBMISSION. Research archive only.**\n\n'+explanation
    notice=(ROOT/base.SOURCE/'NOTICE').read_text(encoding='utf-8')
    nb={'nbformat':4,'nbformat_minor':5,'metadata':{
        'kernelspec':template['metadata']['kernelspec'],'language_info':template['metadata']['language_info'],
        'kaggle':{**template['metadata']['kaggle'],'accelerator':'none','isInternetEnabled':False},
        'team3':manifest.copy()},'cells':[base._cell('markdown','milestone',explanation),*cells,
            base._cell('markdown','license',''.join(template['cells'][5]['source'])+'\n## Notice\n'+notice)]}
    raw=base._json_bytes(nb);manifest['notebook_sha256']=base._sha256(raw)
    output.mkdir(parents=True,exist_ok=False)
    (output/notebook_name).write_bytes(raw)
    (output/'manifest.json').write_bytes(base._json_bytes(manifest))
    (output/'UPLOAD.md').write_text('Import the notebook, attach official competition data, CPU/Internet OFF. '
        'Save & Run All; check gateway logs before manual submission. R09 is unverified; R04 remains fallback.\n',encoding='utf-8')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--milestone',default='R09_M19_20261211');args=p.parse_args()
    print(json.dumps(build(args.output,milestone=args.milestone),indent=2))

if __name__=='__main__':main()
