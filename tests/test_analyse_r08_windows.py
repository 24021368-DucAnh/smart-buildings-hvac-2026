"""Time alignment/accounting tests; no simulator or actual competition claim."""
import copy
import pytest
from team_tools.analyse_r08_windows import partition_pair,WindowError
from team_tools import analyse_r08_windows as windows
from zipfile import ZipFile
import hashlib
import io
import csv
import json
from datetime import datetime,timedelta


def rows(occupancies=(0,2,2,0),cost=.3):
    result=[]
    for i,occupancy in enumerate(occupancies):
        result.append({'timestamp':f'2023-01-01T00:{5*i:02}:00','total_occupancy':occupancy,
            'normalized_productivity_regret':-.1 if occupancy else 0.,'normalized_energy_cost':cost,
            'normalized_carbon_emission':.2,'agent_reward':-((.1 if occupancy else 0)+cost+.2)/3,
            'electricity_energy_cost':1.,'natural_gas_energy_cost':2.,'carbon_emitted':3.})
    return result


def test_partition_contributions_add_to_full_and_align_not_subset_absolute_loss():
    result=partition_pair(rows(),rows(cost=.2),(1.,1.,1.))
    assert result['steps']==4 and result['occupied']['steps']==result['unoccupied']['steps']==2
    expected=(-.1)/3
    assert result['total']['delta_loss_contribution']==pytest.approx(expected)
    assert sum(result[key]['delta_loss_contribution'] for key in ['occupied','unoccupied'])==pytest.approx(expected)
    assert result['occupied']['candidate']['electricity_energy_cost']==2.


def test_no_occupied_rows_is_null_mean_not_comfort_validation():
    result=partition_pair(rows((0,0,0,0)),rows((0,0,0,0)),(1.,1.,1.))
    assert result['occupied']['steps']==0
    assert result['occupied']['baseline']['mean_loss_within_window'] is None
    assert result['occupied']['delta_loss_contribution']==0


@pytest.mark.parametrize('mutate',[
    lambda r:r.pop(),lambda r:r[1].update(timestamp=r[0]['timestamp']),
    lambda r:r[1].update(timestamp='2023-01-01T00:07:00'),
    lambda r:r[1].update(total_occupancy=3),lambda r:r[1].update(total_occupancy=float('nan')),
    lambda r:r[1].update(agent_reward=float('nan')),lambda r:r[1].update(agent_reward=-99.),
])
def test_bad_alignment_or_accounting_fails_closed(mutate):
    baseline=rows();candidate=copy.deepcopy(baseline);mutate(candidate)
    with pytest.raises(WindowError):partition_pair(baseline,candidate,(1.,1.,1.))


def test_invalid_weights_rejected():
    for weights in [(0.,0.,0.),(1.,float('nan'),1.),(-1.,1.,1.)]:
        with pytest.raises(WindowError):partition_pair(rows(),rows(),weights)


def test_zip_binding_fails_before_parsing_members(tmp_path):
    raw=tmp_path/'results.zip';raw.write_bytes(b'wrong ZIP')
    audit={'provenance':{'results_zip_sha256':'0'*64}}
    with pytest.raises(WindowError,match='audited SHA256'):windows.analyse(audit,raw)


def test_member_bytes_bound_to_audit_digest_and_size_limit():
    stream=io.BytesIO()
    with ZipFile(stream,'w') as archive:archive.writestr('reward.csv',b'original')
    stream.seek(0)
    with ZipFile(stream) as archive:
        digest=hashlib.sha256(b'original').hexdigest()
        assert windows.member(archive,'reward.csv',digest)==b'original'
        with pytest.raises(WindowError,match='SHA256'):windows.member(archive,'reward.csv','0'*64)
        with pytest.raises(WindowError,match='size limit'):windows.member(archive,'reward.csv',digest,limit=1)


def test_duplicate_headers_rejected():
    with pytest.raises(WindowError,match='headers'):windows.csv_rows(b'timestamp,timestamp\n1,2\n')


def raw_fixture(tmp_path,mutate=None,steps=8640):
    """Synthetic five-pair archive; never export as actual competition evidence."""
    members={};cases=[]
    for index,scenario in enumerate(windows.reporter.common.ROSTER):
        case={'scenario':scenario,'arm_artifact_sha256':{}}
        for offset,(role,policy,cost) in enumerate([
            ('baseline',windows.reporter.BASELINE,.3),('candidate',windows.reporter.CANDIDATE,.2)]):
            text=io.StringIO(newline='');writer=csv.DictWriter(text,fieldnames=('timestamp',*windows.FIELDS))
            writer.writeheader();start=datetime(2023,1,1)
            loss=(cost+.2)/3
            for i in range(steps):
                writer.writerow({'timestamp':(start+timedelta(seconds=300*i)).isoformat(),
                    'total_occupancy':int(i%2==0),'normalized_productivity_regret':0.,
                    'normalized_energy_cost':cost,'normalized_carbon_emission':.2,'agent_reward':-loss,
                    'electricity_energy_cost':1.,'natural_gas_energy_cost':2.,'carbon_emitted':3.})
            directory=f'raw/r08-fixture-{2*index+offset+1:03}/results/{scenario}/{policy}'
            summary={'policy':policy,'total_steps':8640,'productivity_weight':1.,'energy_weight':1.,'carbon_weight':1.}
            s=json.dumps(summary).encode();r=text.getvalue().encode()
            members[directory+'/summary.json']=s;members[directory+'/reward_components.csv']=r
            case['arm_artifact_sha256'][role]={'summary_sha256':hashlib.sha256(s).hexdigest(),
                'measured_components_sha256':hashlib.sha256(r).hexdigest()}
            case[role]={'loss':loss,'weighted_comfort_loss':0.,'weighted_cost_loss':cost/3,'weighted_carbon_loss':.2/3,
                'measured':{'electricity_energy_cost':steps,'natural_gas_energy_cost':2*steps,
                           'total_energy_cost':3*steps,'total_carbon_emitted':3*steps}}
        cases.append(case)
    audit={'provenance':{'experiment_prefix':'r08-fixture'},'cases':cases,'input_audit_sha256':'a'*64}
    if mutate:mutate(audit,members)
    path=tmp_path/'synthetic.zip'
    from zipfile import ZIP_DEFLATED
    with ZipFile(path,'w',compression=ZIP_DEFLATED) as archive:
        for name,raw in members.items():archive.writestr(name,raw)
    audit['provenance']['results_zip_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    return audit,path


def test_five_pair_raw_accounting_export_and_cli_freshness(tmp_path,monkeypatch):
    audit,path=raw_fixture(tmp_path)
    data=windows.analyse(audit,path)
    assert len(data['cases'])==5 and data['status']=='AUDIT_BOUND_ACCOUNTING'
    assert data['cases'][0]['occupied']['steps']==4320
    # Upstream complete-audit validation is tested in test_report_r08_results.
    monkeypatch.setattr(windows.reporter,'read_audit',lambda p:audit)
    args=['--audit','synthetic-audit.json','--results-zip',str(path),'--output',str(tmp_path/'report')]
    assert windows.main(args)==0
    manifest=json.loads((tmp_path/'report/export_manifest.json').read_text(encoding='utf-8'))
    assert manifest['input_audit_sha256']=='a'*64
    for name,digest in manifest['files_sha256'].items():
        assert hashlib.sha256((tmp_path/'report'/name).read_bytes()).hexdigest()==digest
    assert windows.main(args)==1


def test_raw_summary_and_csv_pin_mismatches_rejected(tmp_path):
    for key in ['summary_sha256','measured_components_sha256']:
        sub=tmp_path/key;sub.mkdir()
        def mutate(audit,members):audit['cases'][0]['arm_artifact_sha256']['baseline'][key]='0'*64
        audit,path=raw_fixture(sub,mutate)
        with pytest.raises(WindowError,match='SHA256'):windows.analyse(audit,path)


def test_pinned_summary_wrong_policy_rejected(tmp_path):
    def mutate(audit,members):
        name=next(n for n in members if n.endswith('summary.json'))
        data=json.loads(members[name]);data['policy']='wrong';raw=json.dumps(data).encode();members[name]=raw
        audit['cases'][0]['arm_artifact_sha256']['baseline']['summary_sha256']=hashlib.sha256(raw).hexdigest()
    audit,path=raw_fixture(tmp_path,mutate)
    with pytest.raises(WindowError,match='policy/steps'):windows.analyse(audit,path)


def test_raw_loss_and_meter_must_reconcile_to_audit(tmp_path):
    audit,path=raw_fixture(tmp_path)
    audit['cases'][0]['baseline']['loss']+=.01
    with pytest.raises(WindowError,match='audited loss'):windows.analyse(audit,path)
    audit['cases'][0]['baseline']['loss']-=.01
    audit['cases'][0]['baseline']['measured']['electricity_energy_cost']+=1
    with pytest.raises(WindowError,match='meter'):windows.analyse(audit,path)


def test_short_raw_csv_rejected_even_with_full_summary(tmp_path):
    audit,path=raw_fixture(tmp_path,steps=2)
    with pytest.raises(WindowError,match='8640'):windows.analyse(audit,path)
