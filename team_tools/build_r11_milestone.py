"""Prepare a self-contained R11 competition notebook, never upload or run it."""
import argparse
import json
from pathlib import Path
from team_tools import build_r06_milestone as base

ROOT=base.ROOT
PILOT_REFERENCE={'source_sha':'220068e4b06fc50cf332f38f4e415392b7dbc3ab',
    'scenario':'building_train_1/fairbanks_1','steps_per_arm':2016,
    'relative_loss_reduction_percent_approx':0.05181660,
    'progression_threshold_percent':0.1,'decision':'BELOW_PROGRESSION_GATE'}
POLICY_SOURCES=(*base.POLICY_SOURCES,('r11-posttrim-redispatch','airflow_redispatch.py',
    'from .pressure_trim import Team3FlowPreservingPressurePolicy, Team3HeatBalancePolicy, trim_pressure'))


def build(output,*,milestone='R11_M21_20261211',pilot_reference=None):
    import re
    if pilot_reference is not None and pilot_reference!=PILOT_REFERENCE:
        raise ValueError('pilot reference differs from audited R11 pilot')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',milestone):raise ValueError('invalid milestone')
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    template_raw=(ROOT/base.TEMPLATE).read_bytes();template=json.loads(template_raw)
    bootstrap=base._template_code(template,1,base.BOOTSTRAP_SHA256)
    adapter=base._template_code(template,4,base.ADAPTER_SHA256)
    old='class SubmissionPolicy(Team3HeatBalancePolicy,'
    if adapter.count(old)!=1:raise ValueError('unexpected pinned adapter')
    adapter=adapter.replace(old,'class SubmissionPolicy(Team3PostTrimRedispatchPolicy,',1)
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
    manifest={'milestone':milestone,'status':'EXPERIMENTAL_PILOT_BELOW_PROGRESSION_GATE','notebook':notebook_name,
        'selected_policy':'Team3PostTrimRedispatchPolicy','control_sha256':control_hash,
        'control_sha256_scope':'Ordered executable cell texts as canonical JSON using inherited builder serializer',
        'source_git_head':head,'numerical_source_dirty':dirty,'sources':records,
        'builder_sha256':base._sha256(Path(__file__).read_bytes()),
        'upstream':provenance,'dev_small_reference':{'status':'NOT_RUN','comparison':'R04/R11'},
        'pilot_reference':pilot_reference if pilot_reference is not None else PILOT_REFERENCE.copy(),'kaggle_score':None,'attribution':{'R04':'Inherited nmindui plus Team3 wrapper and all-zone trim',
            'R11':'One post-trim redispatch at fixed pressure/target/recirculation with same-state component guards',
            'AI_assistance':'Codex implementation/tests/research/tooling/docs','human_hours':None}}
    explanation=f'''# Team 3 — {milestone}

**EXPERIMENTAL_PILOT_BELOW_PROGRESSION_GATE; R11 full comparison NOT RUN.**
Experimental policy Team3PostTrimRedispatchPolicy. R04 remains the release baseline
and fallback. Fairbanks 2016-step pilot at source 220068e4b06fc50cf332f38f4e415392b7dbc3ab
reduced loss approximately 0.05181660%, below the preset 0.1% progression threshold.
No full-suite gain, leaderboard score or release approval has been established.

R11 makes at most one post-trim dispatcher call with fixed pressure, supply target
and recirculation. Modeled per-zone flow, coil, miss and pressure checks apply at
the same state. Future comfort, physical energy and total return are unproven.
Do not start a full run or promote R11 automatically from this notebook.

Control SHA256 `{control_hash}`. Sources inherit nmindui revision 376604497,
Apache-2.0, and Team3 R04 airflow trim. Codex assisted implementation and delivery;
human hours unknown. A manual competition trial remains experimental and unproven.
Attach official competition data; CPU, Internet OFF. Save & Run All, inspect the
official inference gateway log before manual submission. No automatic submission.
'''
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
        'EXPERIMENTAL_PILOT_BELOW_PROGRESSION_GATE. Manual trial remains unproven; no automatic submission. R04 remains fallback.\n',encoding='utf-8')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--milestone',default='R11_M21_20261211');args=p.parse_args()
    print(json.dumps(build(args.output,milestone=args.milestone),indent=2))

if __name__=='__main__':main()
