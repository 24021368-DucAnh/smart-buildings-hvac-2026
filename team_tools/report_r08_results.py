"""Portable report from an already VERIFIED full R08 audit; no simulation.

The upstream auditor authenticates raw exports. This tool checks consistency,
not arbitrary JSON authenticity. Scoped helper reuse is sequential CLI only.
"""
import argparse
from contextlib import contextmanager
import csv
from decimal import Decimal,InvalidOperation
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from team_tools import report_r05_results as common
from team_tools.run_nmindui_r08 import BASELINE,CANDIDATE,GATE_KEYS,COUNT_KEYS,FLOAT_KEYS,valid_boost

ReportError=common.ReportError
AUDIT_SCHEMA='r08-results-audit-v1'
_BASE_DIAGNOSTICS=common.validate_diagnostics
_BASE_DRAW=common.draw_delta_bars


def target_gap(displayed='0.00952',target='0.00938'):
    try:
        score,goal=Decimal(str(displayed)),Decimal(str(target))
        common.require(score.is_finite() and goal.is_finite() and score>0 and goal>=0,'invalid displayed target values')
    except (InvalidOperation,ValueError,TypeError) as exc:
        raise ReportError('invalid displayed target values') from exc
    gap=max(Decimal(0),score-goal)
    return {'basis':'DISPLAYED_SCORE_ARITHMETIC_ONLY','displayed_baseline':str(score),'target':str(goal),
            'absolute_gap':float(gap),'required_relative_reduction':float(gap/score),
            'requires_actual_scored_submission':True,
            'limitation':'Rounded/user-reported leaderboard arithmetic; not a DEV-to-leaderboard forecast or goal verdict.'}


def validate_diagnostics(value,candidate):
    # R08 has no reranking counters. Apply the common R04 trim contracts to both.
    d=_BASE_DIAGNOSTICS(value,False)
    if candidate:
        common.require(valid_boost(value,common.STEPS),'invalid R08 water reset diagnostics')
        d.update({key:common.count(value[key],key) for key in COUNT_KEYS})
        d.update({key:common.number(value[key],key,0) for key in FLOAT_KEYS})
    return d


@contextmanager
def configured_helpers():
    values={'CANDIDATE':CANDIDATE,'REQUIRED_POLICY_FILES':('nmindui_original.py','policy.py','pressure_trim.py','anticipatory_boost.py'),
            'validate_diagnostics':validate_diagnostics}
    old={key:getattr(common,key) for key in values}
    try:
        vars(common).update(values)
        yield
    finally:vars(common).update(old)


def validate_audit(value):
    a=common.record(value,'R08 audit')
    common.require(a.get('schema')==AUDIT_SCHEMA and a.get('status')=='VERIFIED' and a.get('errors')==[],
                   'expected VERIFIED R08 audit with no errors')
    common.require(a.get('observed_guard') is None,'verified audit contains fallback')
    common.require(a.get('suite')=='dev_small' and type(a.get('steps')) is int and a['steps']==8640
        and type(a.get('verified_arms')) is int and a['verified_arms']==10,'expected full five pairs/8640 steps')
    with configured_helpers():
        provenance=common.validate_provenance(a.get('provenance'))
        cases=common.validate_cases(a.get('cases'),a['provenance'],provenance)
        mean=common.validate_mean(a.get('mean'),cases)
    provenance['experiment_prefix']=a['provenance']['experiment_prefix']
    gain=mean['relative_mean_loss_reduction']
    gates={'relative_mean_loss_reduction':gain is not None and gain>=.001,
        'per_case_total_loss_regression':all(c['delta_loss']<=1e-7 for c in cases),
        'per_case_comfort_regression':all(c['delta_weighted_comfort_loss']<=1e-6 for c in cases),
        'activation':any(c['candidate']['diagnostics']['r08_raised_steps']>0 for c in cases),
        'source_and_input_provenance':True,
        'anticipatory_boost_contract':all(valid_boost(c['candidate']['diagnostics'],8640) for c in cases)}
    reported=common.record(a.get('gates'),'R08 gates')
    common.require(set(reported)==GATE_KEYS and all(type(x) is bool for x in reported.values())
                   and reported==gates,'R08 gates disagree with complete paired data')
    decision='ELIGIBLE_FOR_REVIEW' if all(gates.values()) else 'KEEP_R04'
    common.require(a.get('decision')==decision,'decision disagrees with gates')
    ds=[c['candidate']['diagnostics'] for c in cases]
    water={key:sum(d[key] for d in ds) for key in ('r08_decisions','r08_heating_decisions','r08_raised_steps')}
    water={'decisions':water['r08_decisions'],'heating_decisions':water['r08_heating_decisions'],
        'raised_steps':water['r08_raised_steps'],'target_increase_k_sum':sum(d['r08_target_increase_k_sum'] for d in ds),
        'max_target_increase_k':max(d['r08_max_target_increase_k'] for d in ds),
        'max_predicted_pressure_excess':max(d['r08_max_predicted_pressure_excess'] for d in ds)}
    return {'schema':'r08-results-report-v1','input_schema':AUDIT_SCHEMA,'status':'VERIFIED',
        'decision':decision,'suite':'dev_small','steps':8640,'verified_arms':10,
        'baseline_policy':BASELINE,'candidate_policy':CANDIDATE,'mean':mean,'cases':cases,
        'gates':gates,'boost_summary':water,'provenance':provenance}


def read_audit(path):
    def unique(pairs):
        d=dict(pairs);common.require(len(d)==len(pairs),'duplicate audit JSON key');return d
    def finite(text):return common.number(float(text),'audit JSON number')
    with Path(path).open('rb') as stream:
        raw=stream.read(common.MAX_AUDIT_BYTES+1)
    common.require(len(raw)<=common.MAX_AUDIT_BYTES,'audit exceeds size limit')
    data=validate_audit(json.loads(raw,object_pairs_hook=unique,parse_float=finite,parse_constant=finite))
    data['input_audit_sha256']=hashlib.sha256(raw).hexdigest()
    return data


def render_markdown(d):
    lines=['# R08 DEV-SMALL results','',f"Audit: **{d['status']}** · decision: **{d['decision']}**",'',
        'Full development comparison, not leaderboard/holdout evidence or human release approval.','',
        *common.table(('Case','Loss R04','Loss R08','Delta','Water raised steps'),[
            (c['scenario'],f"{c['baseline']['loss']:.10f}",f"{c['candidate']['loss']:.10f}",
             common.signed(c['delta_loss']),c['candidate']['diagnostics']['r08_raised_steps']) for c in d['cases']]),'',
        '## Gates','',*common.table(('Gate','Passed'),list(d['gates'].items())),'',
        '## Weighted components and measured meters','',
        *common.table(('Case','Comfort delta','Cost delta','Carbon delta','Electricity-cost delta','Gas-cost delta'),[
            (c['scenario'],*(common.signed(c[k]) for k in ('delta_weighted_comfort_loss','delta_weighted_cost_loss','delta_weighted_carbon_loss')),
             common.signed(c['delta_measured']['electricity_energy_cost']),common.signed(c['delta_measured']['natural_gas_energy_cost'])) for c in d['cases']]),'',
        'Activation counts water target increases, not inherited fan trim. Nominal pressure feasibility concerns the model/requested capped coils only.','',
        '## Target 0.00938','',
        'Displayed 0.00952 to 0.00938 requires approximately1.47% reduction of that displayed score. '
        'This arithmetic does not predict leaderboard improvement from this DEV loss. Actual scored submission is required.','',
        'Raw ZIP authentication belongs to the source-bound auditor. This reporter only validates the supplied complete audit record. '
        'Use occupied/unoccupied raw-window analysis before drawing recovery/comfort conclusions. No person-hours inferred from CPU/wall time.','']
    return '\n'.join(lines)


def render_figures(cases,output):
    def draw(axis,*args,**kwargs):
        _BASE_DRAW(axis,*args,**kwargs);axis.set_xlabel('R08 − R04 per step')
    old=common.draw_delta_bars
    try:
        common.draw_delta_bars=draw
        common.render_figures(cases,output)
    finally:common.draw_delta_bars=old


def export(d,output):
    output=Path(output)
    common.require(not output.exists() and not output.is_symlink(),'output directory must be new')
    output.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(prefix='.r08-report-',dir=output.parent) as temporary:
        stage=Path(temporary)
        (stage/'R08_RESULTS.md').write_text(render_markdown(d),encoding='utf-8')
        common.write_json(stage/'R08_RESULTS.json',d)
        with (stage/'boost_diagnostics.csv').open('w',encoding='utf-8',newline='') as f:
            writer=csv.writer(f);writer.writerow(('scenario',*COUNT_KEYS,*FLOAT_KEYS))
            for c in d['cases']:writer.writerow((c['scenario'],*(c['candidate']['diagnostics'][k] for k in (*COUNT_KEYS,*FLOAT_KEYS))))
        render_figures(d['cases'],stage)
        files=sorted(stage.iterdir())
        common.write_json(stage/'export_manifest.json',{'schema':'r08-results-export-v1',
            'status':d['status'],'decision':d['decision'],'input_audit_sha256':d['input_audit_sha256'],
            'source_hashes':d['provenance'],
            'files_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}})
        output.mkdir(exist_ok=False)
        for p in [*files,stage/'export_manifest.json']:p.rename(output/p.name)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--audit',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args(argv)
    try:
        d=read_audit(args.audit);d['target_gap']=target_gap();export(d,args.output)
    except (OSError,ValueError,TypeError,KeyError,OverflowError,ImportError,RuntimeError) as exc:
        print('REPORT_REJECTED: '+str(exc),file=sys.stderr);return 1
    print(d['decision']+' | '+str(args.output/'R08_RESULTS.md'));return 0

if __name__=='__main__':raise SystemExit(main())
