"""Build an experimental directional-buffer notebook with explicit negative/pilot status.
AI-assisted packaging; official gateway execution is never performed here.
"""
import argparse
import json
from pathlib import Path
from team_tools import build_r04_milestone as base


def build(output, decision):
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    selected='Team3DirectionalBufferPolicy'
    sources=(*base.POLICY_SOURCES,('directional-buffer','directional_buffer.py','from .pressure_trim import Team3FlowPreservingPressurePolicy'))
    template_raw=(base.ROOT/base.TEMPLATE).read_bytes();template=json.loads(template_raw)
    bootstrap=base._template_code(template,1,base.BOOTSTRAP_SHA256)
    adapter=base._template_code(template,4,base.ADAPTER_SHA256)
    old='class SubmissionPolicy(Team3HeatBalancePolicy,'
    if adapter.count(old)!=1:raise ValueError('adapter class mismatch')
    adapter=adapter.replace(old,f'class SubmissionPolicy({selected},',1)
    executable=[base._cell('code','bootstrap',bootstrap)];records=[]
    for identifier,filename,removed in sources:
        source,record=base._embed_policy(base.SOURCE/filename,removed)
        executable.append(base._cell('code',identifier,source));record['cell_id']=identifier;records.append(record)
    executable.append(base._cell('code','official-server',adapter))
    control=base._sha256(base._json_bytes([''.join(c['source']) for c in executable]))
    head,dirty=base._source_revision(sources)
    if dirty:raise ValueError('commit numerical source first')
    provenance=json.loads((base.ROOT/base.SOURCE/'PROVENANCE.json').read_bytes())
    if records[0]['embedded_sha256']!=provenance['upstream_source_sha256']:raise ValueError('upstream mismatch')
    milestone='DIB_M35_20261211';name=f'Team3_{milestone}.ipynb'
    manifest=dict(milestone=milestone,status='PREPARED_NOT_KAGGLE_VERIFIED',research_decision=decision,
        selected_policy=selected,notebook=name,source_git_head=head,numerical_source_dirty=False,
        control_sha256=control,control_sha256_scope='SHA-256 of ordered code cell texts as UTF-8 JSON, ensure_ascii=False, indent2, finalLF',
        sources=records,upstream={k:provenance[k] for k in ('upstream_author','upstream_url','upstream_selected_version','upstream_license_observed','upstream_source_sha256')},builder_sha256=base._sha256(Path(__file__).read_bytes()),
        source_repository='https://github.com/24021368-DucAnh/smart-buildings-hvac-2026',kaggle_score=None,
        attribution={'inherited':'nmindui V2 full thermal observer, learning, classifier, dispatch and plant; Team3 R04 airflow-preserving pressure trim',
            'team_question':'Signed learner-innovation EWMA versus fixed half-noise ablation, retaining exact parent model',
            'prior_team':'R08/R10 already investigated asymmetric issued-forecast buffers; this does not claim their invention',
            'AI_assistance':'Codex research, implementation, tests, evaluation and packaging','human_hours':'UNKNOWN'})
    text=f'''# Team3 — {milestone}

**PREPARED_NOT_KAGGLE_VERIFIED**. Research decision: **{decision}**.
Experimental archive for review; R04 remains the selected baseline unless full evidence separately promotes this policy. This notebook is not a new verified leaderboard improvement. No automatic submission.

Control SHA-256 `{control}`. Source `{head}`. Selected policy `{selected}`.
Inherits nmindui V2, revision376604497, Apache-2.0, and the team's R04 trim. Signed buffers use the existing learner innovation,48valid transitions and1hstartup retention. Old team R08/R10 already explored asymmetric forecast buffers. The new question requires a half-noise ablation; DEV evidence does not predict leaderboard gain or guarantee comfort. Codex assisted all new work; human hours unknown.

Attach official competition data; use CPU/Internet off. Actual gateway and Kaggle score remain unverified. Do not substitute the CPU research runner for this competition notebook.
'''
    notice=(base.ROOT/base.SOURCE/'NOTICE').read_text()
    notebook=dict(nbformat=4,nbformat_minor=5,cells=[base._cell('markdown','milestone',text),*executable,
        base._cell('markdown','license',''.join(template['cells'][5]['source'])+'\n'+notice)],
        metadata={'kernelspec':template['metadata']['kernelspec'],'language_info':template['metadata']['language_info'],
            'kaggle':{**template['metadata']['kaggle'],'accelerator':'none'},'team3':manifest.copy()})
    raw=base._json_bytes(notebook);manifest['notebook_sha256']=base._sha256(raw)
    output.mkdir(parents=True)
    (output/name).write_bytes(raw);(output/'manifest.json').write_bytes(base._json_bytes(manifest))
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);p.add_argument('--decision',required=True);a=p.parse_args()
    print(json.dumps(build(a.output,a.decision),indent=2))
