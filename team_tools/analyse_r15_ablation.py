"""Compare immutable R13/R14/R15 report metadata offline; never run a policy."""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
BASELINE='team3_flow_pressure_r04'
POLICIES={'R13':'team3_empty_recovery_r13','R14':'team3_two_step_pulse_r14',
          'R15':'team3_recovered_pulse_r15'}
CASES=('building_train_1/fairbanks_1','building_train_2/denver_8',
       'building_train_4/phoenix_8','building_train_5/atlanta_6','building_train_7/singapore_6')
SNAPSHOTS={
    'R13':('233661abe78972f20bc6cf981d906519252ce8c2','7650b0e04ffa275fdd731802f628aeb6ccfa8bb1'),
    'R14':('dcc83c6b61f3c047364c48bbbdc1402c33cc71f3','bc8f06a02a9e0ecdd63a17f8ebccc4a61b589d71'),
    'R15':('b791f870548798f07abed6174e7460bbc6446d1d','a8ccb8f78ca1bfd0a3fb413f934092b8c861c0ef')}
SOURCE='team/research/nmindui_20261209/'
COMMON_FILES=('nmindui_original.py','policy.py')
COMPONENT_FILES={'R13':('empty_confirm.py','empty_recovery.py'),
                 'R14':('two_step_pulse.py',),
                 'R15':('empty_confirm.py','empty_recovery.py','two_step_pulse.py','recovered_pulse.py')}
COMPONENTS=('comfort','cost','carbon')


def require(ok,message):
    if not ok:raise ValueError(message)


def number(value):
    require(type(value) in (int,float) and math.isfinite(value),'finite numeric metric required')
    return float(value)


def close(a,b,label,tol=1e-12):
    require(math.isclose(number(a),number(b),rel_tol=1e-12,abs_tol=tol),label+' mismatch')


def metrics(arm):
    result={'loss':number(arm['loss']),
            **{k:number(arm['weighted_'+k+'_loss']) for k in COMPONENTS}}
    require(all(v>=0 for v in result.values()),'negative loss metric')
    close(math.fsum(result[k] for k in COMPONENTS),result['loss'],'component sum',1e-8)
    return result


def validate_report(name,data):
    policy=POLICIES[name]
    require(data.get('status')=='VERIFIED_FULL' and type(data.get('steps_per_arm')) is int
            and data['steps_per_arm']==8640 and type(data.get('arm_count')) is int
            and data['arm_count']==10,'full five-case metadata required')
    rows=data['rows'];require(len(rows)==5 and tuple(r['scenario'] for r in rows)==CASES,'exact roster required')
    parsed={}
    for row in rows:
        b,c=metrics(row['baseline']),metrics(row['candidate'])
        close(row['delta_loss'],c['loss']-b['loss'],'delta loss')
        for key in COMPONENTS:close(row['delta_weighted_'+key+'_loss'],c[key]-b[key],'delta '+key)
        diag=row['candidate']['diagnostics'];keys=[]
        if name in ('R14','R15'):keys.append('pulse_selected_plans')
        if name in ('R13','R15'):keys.extend(('empty_early_confirm_steps','empty_recovery_preheat_steps'))
        require(all(type(diag.get(k)) is int and diag[k]>=0 for k in keys),'invalid activation counts')
        parsed[row['scenario']]={'baseline':b,'candidate':c,'diagnostics':{k:diag[k] for k in keys}}
    means=data['mean_loss'];require(set(means)=={BASELINE,policy},'wrong policy means')
    mb=math.fsum(v['baseline']['loss'] for v in parsed.values())/5
    mc=math.fsum(v['candidate']['loss'] for v in parsed.values())/5
    close(means[BASELINE],mb,'baseline mean');close(means[policy],mc,'candidate mean')
    require(mb>0,'positive baseline loss required')
    close(data['relative_loss_reduction'],(mb-mc)/mb,'relative reduction')
    artifacts={}
    for a in data['verified_artifacts']:
        identity=(a['scenario'],a['policy']);require(identity not in artifacts,'duplicate artifact identity')
        value=a['measured_components_sha256']
        require(isinstance(value,str) and re.fullmatch('[0-9a-f]{64}',value),'invalid reported CSV hash')
        artifacts[identity]=value
    require(set(artifacts)=={(s,p) for s in CASES for p in (BASELINE,policy)},'exact artifact set required')
    return parsed,artifacts


def normalized_trim(source):
    """Inline only the documented extraction before comparing complete ASTs."""
    tree=ast.parse(source)
    classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Team3FlowPreservingPressurePolicy']
    require(len(classes)==1,'expected pressure trim class required')
    cls=classes[0]
    helper=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_trim_selected_plan']
    require(len(helper)<=1,'ambiguous pressure trim helper')
    if helper:
        dispatch=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_dispatch']
        require(len(dispatch)==1 and len(dispatch[0].body)==2,'unexpected trim extraction')
        call=ast.parse('def f():\n    return self._trim_selected_plan(plan, max_flow)').body[0].body[0]
        require(ast.dump(dispatch[0].body[1])==ast.dump(call),'unexpected trim helper call')
        args=ast.parse('def f(self, plan, max_flow): pass').body[0].args
        require(not helper[0].decorator_list and ast.dump(helper[0].args)==ast.dump(args),'unexpected trim helper signature')
        body=helper[0].body[1:] if ast.get_docstring(helper[0]) is not None else helper[0].body
        dispatch[0].body=dispatch[0].body[:1]+body;cls.body.remove(helper[0])
    return ast.dump(tree,include_attributes=False)


def verify_composition(source):
    tree=ast.parse(source)
    classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Team3RecoveredPulsePolicy']
    bases=('Team3TwoStepPulsePolicy','Team3EmptyRecoveryPolicy')
    require(len(classes)==1 and tuple(getattr(n,'id',None) for n in classes[0].bases)==bases,
            'unexpected R15 composition order')
    imports={a.asname or a.name:(n.level,n.module,a.name) for n in tree.body
             if isinstance(n,ast.ImportFrom) for a in n.names}
    for name,module in zip(bases,('two_step_pulse','empty_recovery')):
        require(imports.get(name)==(1,module,name),'unexpected composition parent import')


def verify_components(files):
    for name,paths in COMPONENT_FILES.items():
        require(set(files[name])==set((*paths,*COMMON_FILES,'pressure_trim.py')),'source component set mismatch')
        for path in paths:
            require(files[name][path]==files['R15'][path],'parent component changed:'+path)
        for path in COMMON_FILES:
            require(files[name][path]==files['R15'][path],'shared component changed:'+path)
    trims=[files[n]['pressure_trim.py'] for n in POLICIES]
    require(len({normalized_trim(s) for s in trims})==1,'pressure trim arithmetic differs after expected extraction')
    verify_composition(files['R15']['recovered_pulse.py'])
    return {'pressure_trim_bytes_identical':len(set(trims))==1,
            'pressure_trim_normalized_ast_identical':True,
            'pressure_trim_difference':'R13 inline trim versus R14/R15 helper extraction; helper inlining gives identical complete module AST.',
            'composition_order':['Team3TwoStepPulsePolicy','Team3EmptyRecoveryPolicy'],
            'limit':'Source arithmetic normalization is not a general proof of runtime equivalence under arbitrary subclass overrides.'}


def analyse(reports):
    require(set(reports)==set(POLICIES),'exact three report profiles required')
    verified={name:validate_report(name,reports[name]) for name in POLICIES}
    cases=[]
    for scenario in CASES:
        rows={name:verified[name][0][scenario] for name in POLICIES}
        hashes={name:verified[name][1][scenario,BASELINE] for name in POLICIES}
        require(len(set(hashes.values()))==1,'reported R04 CSV hashes differ:'+scenario)
        b=rows['R15']['baseline']
        for row in rows.values():
            for key in b:close(row['baseline'][key],b[key],'paired baseline '+key)
        c={name:row['candidate'] for name,row in rows.items()}
        identical=verified['R15'][1][scenario,POLICIES['R15']]==verified['R13'][1][scenario,POLICIES['R13']]
        if identical:
            for key in b:close(c['R15'][key],c['R13'][key],'identical candidate CSV '+key)
        cases.append({'scenario':scenario,'reported_baseline_csv_sha256':hashes['R15'],
            'r15_pulse_plans':rows['R15']['diagnostics']['pulse_selected_plans'],
            'r15_early_confirm_steps':rows['R15']['diagnostics']['empty_early_confirm_steps'],
            'r15_recovery_steps':rows['R15']['diagnostics']['empty_recovery_preheat_steps'],
            'r15_vs_r13_reported_candidate_csv_identical':identical,
            'delta_r15_minus_r13':{k:c['R15'][k]-c['R13'][k] for k in b},
            'delta_r15_minus_r14':{k:c['R15'][k]-c['R14'][k] for k in b},
            'interaction':{k:c['R15'][k]-c['R13'][k]-c['R14'][k]+b[k] for k in b}})
    baseline_mean=math.fsum(verified['R15'][0][s]['baseline']['loss'] for s in CASES)/5
    removal=math.fsum(max(verified['R15'][0][s]['candidate']['loss']
                          -verified['R15'][0][s]['baseline']['loss'],0.) for s in CASES)/5
    gain=reports['R15']['relative_loss_reduction']
    return {'schema':'r15-reported-ablation-v1','status':'REPORTED_ARITHMETIC_CHECKED_NOT_RAW_AUDIT',
        'cases':cases,'mean_reported_relative_reductions':{n:reports[n]['relative_loss_reduction'] for n in POLICIES},
        'regression_removal_counterfactual':{'mean_loss_removed':removal,
            'extra_relative_gain':removal/baseline_mean,'resulting_relative_gain':gain+removal/baseline_mean,
            'assumption':'Replace only the observed positive R15-minus-R04 case deltas with zero; all other case losses unchanged.',
            'limit':'Arithmetic prioritization only, not a feasible controller, global bound or Kaggle prediction.'},
        'limits':['Reports and participating source bytes are bound to immutable Git revisions.',
            'Reported CSV hash identity is not independent authentication of raw CSV contents or execution.',
            'Differences describe complete trajectories, not event-level causal attribution.',
            'Do not sum gains, open holdout, infer a Kaggle score or promote from this analysis.']}


def load(root):
    def show(rev,path):return subprocess.check_output(['git','show',rev+':'+path],cwd=root)
    reports={};sources={};bindings={}
    for name,(ref,run) in SNAPSHOTS.items():
        raw=show(ref,SOURCE+name+'_RESULTS.json');d=json.loads(raw)
        require(d.get('source_sha')==run,'unexpected run source:'+name)
        reports[name]=d
        sources[name]={p:show(run,SOURCE+p).replace(b'\r\n',b'\n')
                       for p in (*COMPONENT_FILES[name],*COMMON_FILES,'pressure_trim.py')}
        bindings[name]={'report_git_revision':ref,'run_source_sha':run,
            'report_sha256':hashlib.sha256(raw).hexdigest(),
            'component_source_sha256_lf':{p:hashlib.sha256(v).hexdigest() for p,v in sources[name].items()}}
    shared=verify_components(sources)
    manifest_raw=show(SNAPSHOTS['R15'][0],'team/submission/Team3_R15_M29_20261211.manifest.json')
    manifest=json.loads(manifest_raw)
    declared={r['path']:r['canonical_original_sha256'] for r in manifest['sources']}
    actual={SOURCE+p:hashlib.sha256(raw).hexdigest() for p,raw in sources['R15'].items()}
    require(declared==actual,'R15 notebook source manifest differs from all participating source files')
    bindings['R15']['notebook_source_manifest_sha256']=hashlib.sha256(manifest_raw).hexdigest()
    result=analyse(reports);result['provenance']=bindings;result['shared_dependency_check']=shared
    return result


def markdown(data):
    lines=['# R13/R14/R15 reported ablation','',
        '**Offline metadata/source comparison; not an independent raw full audit or score.**','',
        '| Case | R15−R13 loss | Comfort | Cost | Carbon | Pulse plans | Same reported R13/R15 CSV |',
        '|---|---:|---:|---:|---:|---:|---|']
    for c in data['cases']:
        d=c['delta_r15_minus_r13']
        lines.append('| '+c['scenario']+' | '+' | '.join(f'{d[k]:+.10g}' for k in ('loss',*COMPONENTS))
                     +f" | {c['r15_pulse_plans']} | {c['r15_vs_r13_reported_candidate_csv_identical']} |")
    lines+=['','## Interaction: R15−R13−R14+R04','',
            '| Case | Loss residual |','|---|---:|']
    lines += [f"| {c['scenario']} | {c['interaction']['loss']:+.10g} |" for c in data['cases']]
    budget=data['regression_removal_counterfactual']
    lines+=['','## Removing only observed regressions, holding other results fixed','',
        f"Extra DEV relative improvement: {budget['extra_relative_gain']*100:.8f} percentage points; "
        f"resulting DEV gain: {budget['resulting_relative_gain']*100:.8f}%.",
        budget['assumption'],budget['limit']]
    source=data.get('shared_dependency_check')
    if source:
        lines+=['','## Shared dependency difference','',source['pressure_trim_difference'],
                'R15 composition: '+' → '.join(source['composition_order'])+'.',source['limit']]
    return '\n'.join([*lines,'',*data['limits'],''])


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args(argv)
    data=load(ROOT);args.output.mkdir(parents=True,exist_ok=False)
    (args.output/'R15_ABLATION.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    (args.output/'R15_ABLATION.md').write_text(markdown(data),encoding='utf-8')
    manifest={'schema':'r15-ablation-export-v1','status':data['status'],'files_sha256':
        {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.output.iterdir())}}
    (args.output/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    print(data['status']+' | '+str(args.output/'R15_ABLATION.md'))


if __name__=='__main__':main()
