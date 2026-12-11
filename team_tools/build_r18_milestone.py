"""Prepare a self-contained R18 competition notebook, never upload or run it."""
import argparse
import json
from pathlib import Path
from team_tools import build_r06_milestone as base

ROOT=base.ROOT
POLICY_SOURCES=(*base.POLICY_SOURCES,('r18-occupancy-rearm','occupancy_rearm.py',
    'from .pressure_trim import Team3FlowPreservingPressurePolicy'))


def build(output,*,milestone='R18_M34_20261211',pilot_reference=None):
    import re
    if pilot_reference is not None:
        if not isinstance(pilot_reference, dict):raise ValueError('pilot reference must be metadata dict')
        pilot_reference=json.loads(json.dumps(pilot_reference, allow_nan=False))
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*',milestone):raise ValueError('invalid milestone')
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    template_raw=(ROOT/base.TEMPLATE).read_bytes();template=json.loads(template_raw)
    bootstrap=base._template_code(template,1,base.BOOTSTRAP_SHA256)
    adapter=base._template_code(template,4,base.ADAPTER_SHA256)
    old='class SubmissionPolicy(Team3HeatBalancePolicy,'
    if adapter.count(old)!=1:raise ValueError('unexpected pinned adapter')
    adapter=adapter.replace(old,'class SubmissionPolicy(Team3OccupancyRearmPolicy,',1)
    body='    pass\n'
    if adapter.count(body)!=1:raise ValueError('unexpected pinned adapter body')
    adapter=adapter.replace(body,'''    def get_action(self, obs):
        action = super().get_action(obs)
        try:
            k = getattr(self, "_r18_gateway_action_calls", 0) + 1
            self._r18_gateway_action_calls = k
            if k in (1, 288, 2016, 8640):
                import json
                import sys
                print("R18_DIAG " + json.dumps({
                    "k": k, "policy": self.name, "nz": int(self.nz),
                    "has_count": self.count_col is not None,
                    "has_now": self.now_col is not None,
                    "rearm_events": int(self.r18_rearm_events),
                    "released_zone_steps": int(self.r18_released_zone_steps),
                }, sort_keys=True), file=sys.stderr, flush=True)
        except Exception:
            pass
        return action
''',1)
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
    decision=pilot_reference.get('decision') if pilot_reference is not None else None
    rejected=isinstance(decision,str) and decision.startswith('STOP')
    status='RESEARCH_ONLY_PILOT_REJECTED' if rejected else 'PREPARED_NOT_KAGGLE_VERIFIED'
    pilot_notice=(f'Pilot decision `{decision}`. Keep this artifact for research; do not promote R18.'
                  if rejected else 'Pilot execution status is in manifest metadata; packaging is not execution.')
    notebook_name=f'Team3_{milestone}.ipynb'
    manifest={'milestone':milestone,'status':status,'notebook':notebook_name,
        'selected_policy':'Team3OccupancyRearmPolicy','control_sha256':control_hash,
        'control_sha256_scope':'Ordered executable cell texts as canonical JSON using inherited builder serializer',
        'source_git_head':head,'numerical_source_dirty':dirty,'sources':records,
        'builder_sha256':base._sha256(Path(__file__).read_bytes()),
        'upstream':provenance,'dev_small_reference':{'status':'NOT_RUN','comparison':'R04/R18'},
        'pilot_status':'NOT_RUN','kaggle_score':None,'attribution':{'R04':'Inherited nmindui plus Team3 wrapper and all-zone trim',
            'R18':'Clear stale departure ledger after a delayed return and rearm the unchanged departure classifier',
            'AI_assistance':'Codex implementation/tests/research/tooling/docs','human_hours':None}}
    if pilot_reference is not None:
        manifest['pilot_reference']=pilot_reference
        manifest.pop('pilot_status')
    explanation=f'''# Team 3 — {milestone}

**{status}; R18 full comparison NOT RUN.**
Experimental policy Team3OccupancyRearmPolicy. R04 remains the release baseline.
No full-suite gain, leaderboard score or release approval is established here.
{pilot_notice}

R18 observes the inherited delayed positive occupancy transition after a departure,
clears the stale departure ledger and released flags, and rearms the unchanged
classifier for later departures. It releases no zone at the return itself.
This uses inferred occupancy, with no ground-truth occupancy or comfort guarantee.
Models, schedules, classifier thresholds, samples, normalizers and plant control
remain inherited from R04. The frozen holdout stays closed.

Control SHA256 `{control_hash}`. Sources inherit nmindui revision 376604497,
Apache-2.0, and Team3 R04 airflow trim. Codex assisted implementation, tests and
delivery; human hours are unknown. Attach official competition data; CPU,
Internet OFF. Save & Run All, inspect the official inference gateway log,
then submit manually only when instructed. No automatic competition submission.

The M34 adapter emits `R18_DIAG` JSON to stderr at calls 1, 288, 2016 and 8640.
It reports structural availability and activation counters only. Its synthetic
wiring test uses a stub server; that is NOT a real competition gateway run.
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
        f'{status}. {pilot_notice} Manual submission only; R04 remains baseline.\n',encoding='utf-8')
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--milestone',default='R18_M34_20261211');args=p.parse_args()
    print(json.dumps(build(args.output,milestone=args.milestone),indent=2))

if __name__=='__main__':main()
