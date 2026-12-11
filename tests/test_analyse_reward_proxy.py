"""Offline diagnostics; official reward objects only, never a simulator rollout."""
import copy
import json
import math
import csv
import io
import hashlib
from zipfile import ZipFile,ZIP_DEFLATED
import pandas as pd
import pytest
from team_tools import analyse_reward_proxy as proxy
from smart_buildings.smart_control.reward.electricity_energy_cost import ElectricityEnergyCost
from smart_buildings.smart_control.reward.natural_gas_energy_cost import NaturalGasEnergyCost
from smart_buildings.smart_control.reward.setpoint_energy_carbon_regret import SetpointEnergyCarbonRegretFunction
from smart_buildings.smart_control.utils.test_utils import get_test_reward_info


def scales():
    return proxy.RewardScales(320000.,820000.,.6,.2,.2)


def response(stamp,electricity=100000.,gas=200000.):
    start=pd.Timestamp(stamp);end=start+pd.Timedelta(seconds=300)
    reward=SetpointEnergyCarbonRegretFunction(300.,0.,320000.,820000.,5.,
        ElectricityEnergyCost(),NaturalGasEnergyCost(),.6,.2,.2)
    info=get_test_reward_info(zone_temp_occupancies=[],air_handler_energies=[('a',electricity,0.)],
        boiler_energies=[('b',gas,0.)],start_timestamp=start,end_timestamp=end)
    return reward.compute_reward(info)


@pytest.mark.parametrize('stamp',[
    '2023-01-03T05:55:00','2023-01-03T06:00:00','2023-01-03T12:00:00',
    '2023-01-02T12:00:00','2023-01-07T12:00:00','2023-07-03T19:00:00',
    '2023-01-03T06:00:00-08:00',
])
def test_marginal_coefficients_reproduce_official_weighted_energy_loss(stamp):
    d=proxy.marginal_coefficients(stamp,scales())
    expected=-response(stamp).agent_reward_value
    actual=d['electric_loss_per_w']*100000+d['gas_loss_per_w']*200000
    assert actual==pytest.approx(expected,abs=2e-8,rel=2e-6)
    assert d['electric_to_gas_ratio']==pytest.approx(d['electric_loss_per_w']/d['gas_loss_per_w'])


def row(stamp='2023-01-03T12:00:00'):
    r=response(stamp)
    return {'timestamp':stamp,'electricity_energy_cost':r.electricity_energy_cost,
        'natural_gas_energy_cost':r.natural_gas_energy_cost,'carbon_emitted':r.carbon_emitted,
        'normalized_energy_cost':r.normalized_energy_cost,'normalized_carbon_emission':r.normalized_carbon_emission}


def test_money_split_reconciles_float32_meter_values_to_official_loss():
    r=row();d=proxy.split_row(r,scales())
    assert d['electric_power_w']==pytest.approx(100000.,rel=2e-6)
    assert d['gas_power_w']==pytest.approx(200000.,rel=2e-6)
    assert d['electric_loss']+d['gas_loss']==pytest.approx(-response(r['timestamp']).agent_reward_value,abs=2e-8)


def test_timestamp_is_reward_start_not_previous_interval():
    r=row('2023-01-03T06:00:00');r['timestamp']='2023-01-03T05:55:00'
    with pytest.raises(proxy.ProxyError,match='reconcile'):proxy.split_row(r,scales())


@pytest.mark.parametrize('field,value',[
    ('electricity_energy_cost',float('nan')),('natural_gas_energy_cost',-1.),
    ('carbon_emitted',99.),('normalized_energy_cost',99.),('timestamp','bad'),
])
def test_invalid_or_mismatched_row_rejected(field,value):
    r=row();r[field]=value
    with pytest.raises(proxy.ProxyError):proxy.split_row(r,scales())


def test_invalid_scales_and_zero_energy_weights():
    for values in [(0,820000,.6,.2,.2),(320000,820000,-1,.2,.2),
                   (320000,820000,0,0,0),(320000,float('inf'),.6,.2,.2)]:
        with pytest.raises(proxy.ProxyError):proxy.marginal_coefficients('2023-01-03',proxy.RewardScales(*values))
    d=proxy.marginal_coefficients('2023-01-03',proxy.RewardScales(320000,820000,1,0,0))
    assert d['electric_to_gas_ratio'] is None and d['electric_loss_per_w']==d['gas_loss_per_w']==0


def test_tariff_override_and_missing_scalar_rejected():
    valid='\n'.join(f'{k} = {v}' for k,v in zip(proxy.SCALARS,[320000,820000,.6,.2,.2]))
    assert proxy.parse_scales(valid)==scales()
    with pytest.raises(proxy.ProxyError):proxy.parse_scales(valid+'\nElectricityEnergyCost.weekday_energy_prices = [1]*24')
    with pytest.raises(proxy.ProxyError):proxy.parse_scales(valid.replace('max_electricity_rate','missing'))


def test_electric_only_fraction_bound_is_not_score_prediction():
    d=proxy.opportunity_budget(mean_loss=.01,electric_loss=.002,gas_loss=.007)
    assert d['electric_share']==pytest.approx(.2)
    assert d['pump_slack_optimistic_total_relative_bound']==pytest.approx(.2*(1-1/1.03))
    assert 'predicted_kaggle_score' not in d
    assert d['illustrative_dev_fraction']==pytest.approx(.014705882352941176)


def test_wrong_zip_rejected_before_raw_parse(tmp_path,monkeypatch):
    monkeypatch.setattr(proxy,'read_verified_audit',lambda *args:{'provenance':{'results_zip_sha256':'0'*64}})
    p=tmp_path/'bad.zip';p.write_bytes(b'wrong')
    with pytest.raises(proxy.ProxyError,match='ZIP'):proxy.analyse('audit.json',p,tmp_path)


def test_fresh_export_hashes(tmp_path):
    d={'schema':'reward-proxy-analysis-v1','status':'OFFLINE_ACCOUNTING','cases':[],
       'aggregate':proxy.opportunity_budget(.01,.002,.007),'source':{},'limits':['No gain prediction.']}
    proxy.export(d,tmp_path/'out')
    m=json.loads((tmp_path/'out/export_manifest.json').read_text(encoding='utf-8'))
    assert 'PROXY_ALIGNMENT.json' in m['files_sha256']
    for name,digest in m['files_sha256'].items():
        assert hashlib.sha256((tmp_path/'out'/name).read_bytes()).hexdigest()==digest
    with pytest.raises(proxy.ProxyError):proxy.export(d,tmp_path/'out')


def test_export_zero_energy_weights_displays_missing_ratio(tmp_path):
    case={'scenario':'synthetic','ratio_min':None,'ratio_median':None,'ratio_max':None,
          'electric_loss':0.,'gas_loss':0.,'regimes':[]}
    d={'schema':'reward-proxy-analysis-v1','status':'OFFLINE_ACCOUNTING','cases':[case],
       'aggregate':proxy.opportunity_budget(.01,0.,0.),'source':{},'limits':['Synthetic unit fixture.']}
    proxy.export(d,tmp_path/'out')
    assert 'n/a' in (tmp_path/'out/PROXY_ALIGNMENT.md').read_text(encoding='utf-8')


@pytest.fixture(scope='module')
def synthetic_csv():
    """Baseline-only unit input; the upstream full audit is validated separately."""
    from functools import lru_cache
    @lru_cache(None)
    def hourly(stamp):return row(stamp)
    stream=io.StringIO(newline='');fieldnames=None;writer=None;cost=[];carbon=[]
    for i in range(8640):
        stamp=pd.Timestamp('2023-01-03')+pd.Timedelta(seconds=300*i)
        d=dict(hourly(stamp.floor('h').isoformat()));d['timestamp']=stamp.isoformat()
        d.update(agent_reward=-.2*(d['normalized_energy_cost']+d['normalized_carbon_emission']),
            normalized_productivity_regret=0.,total_occupancy=0.)
        if writer is None:
            fieldnames=list(d);writer=csv.DictWriter(stream,fieldnames=fieldnames);writer.writeheader()
        writer.writerow(d);cost.append(.2*d['normalized_energy_cost']);carbon.append(.2*d['normalized_carbon_emission'])
    return stream.getvalue().encode(),math.fsum(cost)/8640,math.fsum(carbon)/8640


def archive_fixture(tmp_path,synthetic_csv,tamper=None):
    raw,cost,carbon=synthetic_csv;members={};cases=[]
    scalar_text='\n'.join(f'{k} = {v}' for k,v in zip(proxy.SCALARS,[320000,820000,.6,.2,.2]))
    scalar_text+='\n# Private raw comment: C:/Users/HiddenAccount/not-for-public\n'
    config=scalar_text.encode();model={p:hashlib.sha256((proxy.ROOT/p).read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in proxy.MODEL_PATHS}
    roster=('building_train_1/fairbanks_1','building_train_2/denver_8','building_train_4/phoenix_8','building_train_5/atlanta_6','building_train_7/singapore_6')
    for i,scenario in enumerate(roster):
        folder=tmp_path/'scenarios'/scenario;folder.mkdir(parents=True);(folder/'config.gin').write_bytes(config)
        base=f'raw/unit-fixture-{2*i+1:03}'
        receipt={'numeric_sources_sha256':dict(model),'owner':'C:/Users/HiddenAccount/raw-receipt',
            'scenario_configs':[{'scenario':scenario,'hashes':{'config.gin':hashlib.sha256(config).hexdigest()}}]}
        summary={'policy':'team3_flow_pressure_r04','total_steps':8640,'productivity_weight':.6,'energy_weight':.2,'carbon_weight':.2}
        directory=base+'/results/'+scenario+'/team3_flow_pressure_r04'
        members[base+'/run.json']=json.dumps(receipt).encode();members[directory+'/summary.json']=json.dumps(summary).encode()
        members[directory+'/reward_components.csv']=raw
        pins={'receipt_sha256':hashlib.sha256(members[base+'/run.json']).hexdigest(),
            'summary_sha256':hashlib.sha256(members[directory+'/summary.json']).hexdigest(),
            'measured_components_sha256':hashlib.sha256(raw).hexdigest()}
        cases.append({'scenario':scenario,'arm_artifact_sha256':{'baseline':pins},
            'baseline':{'loss':cost+carbon,'weighted_cost_loss':cost,'weighted_carbon_loss':carbon,'weighted_comfort_loss':0.}})
    if tamper:
        case=cases[0];pins=case['arm_artifact_sha256']['baseline'];base='raw/unit-fixture-001'
        directory=base+'/results/'+case['scenario']+'/team3_flow_pressure_r04'
        if tamper in ('model','gin'):
            name=base+'/run.json';r=json.loads(members[name])
            if tamper=='model':r['numeric_sources_sha256'][proxy.MODEL_PATHS[0]]='0'*64
            else:r['scenario_configs'][0]['hashes']['config.gin']='0'*64
            members[name]=json.dumps(r).encode();pins['receipt_sha256']=hashlib.sha256(members[name]).hexdigest()
        elif tamper in ('policy','weights'):
            name=directory+'/summary.json';s=json.loads(members[name]);s['policy' if tamper=='policy' else 'energy_weight']='wrong' if tamper=='policy' else .9
            members[name]=json.dumps(s).encode();pins['summary_sha256']=hashlib.sha256(members[name]).hexdigest()
        elif tamper=='gap':
            name=directory+'/reward_components.csv';reader=csv.DictReader(io.StringIO(members[name].decode()));rows=list(reader)
            rows[1]['timestamp']=rows[0]['timestamp'];s=io.StringIO(newline='');writer=csv.DictWriter(s,fieldnames=reader.fieldnames);writer.writeheader();writer.writerows(rows)
            members[name]=s.getvalue().encode();pins['measured_components_sha256']=hashlib.sha256(members[name]).hexdigest()
        else:pins['receipt_sha256' if tamper=='receipt_sha' else 'measured_components_sha256']='0'*64
    path=tmp_path/'synthetic.zip'
    with ZipFile(path,'w',compression=ZIP_DEFLATED) as z:
        for name,value in members.items():z.writestr(name,value)
    audit={'provenance':{'experiment_prefix':'unit-fixture','results_zip_sha256':hashlib.sha256(path.read_bytes()).hexdigest()},
        'input_audit_sha256':'a'*64,'cases':cases}
    return audit,path,tmp_path/'scenarios'


@pytest.mark.parametrize('kind',['r07','r08'])
def test_complete_raw_wiring_and_private_receipt_fields_are_not_exported(tmp_path,synthetic_csv,monkeypatch,kind):
    audit,path,scenarios=archive_fixture(tmp_path,synthetic_csv);seen=[]
    def reader(p,k):seen.append(k);return audit
    monkeypatch.setattr(proxy,'read_verified_audit',reader)
    result=proxy.analyse('synthetic-audit.json',path,scenarios,kind)
    assert seen==[kind] and len(result['cases'])==5
    assert 'HiddenAccount' not in json.dumps(result)
    assert result['aggregate']['electric_loss']>0 and result['aggregate']['gas_loss']>0


@pytest.mark.parametrize('tamper',['model','gin','receipt_sha','csv_sha','policy','weights','gap'])
def test_raw_provenance_and_alignment_mutations_fail_closed(tmp_path,synthetic_csv,monkeypatch,tamper):
    audit,path,scenarios=archive_fixture(tmp_path,synthetic_csv,tamper)
    monkeypatch.setattr(proxy,'read_verified_audit',lambda *args:audit)
    with pytest.raises((proxy.ProxyError,ValueError)):proxy.analyse('synthetic-audit.json',path,scenarios)


def test_audit_kind_dispatches_to_exact_validated_reporter(monkeypatch):
    from team_tools import report_r07_results as r07,report_r08_results as r08
    monkeypatch.setattr(r07,'read_audit',lambda p:'r07-sentinel')
    monkeypatch.setattr(r08,'read_audit',lambda p:'r08-sentinel')
    assert proxy.read_verified_audit('unused','r07')=='r07-sentinel'
    assert proxy.read_verified_audit('unused','r08')=='r08-sentinel'
