from concurrent.futures import ThreadPoolExecutor
import json, os, subprocess, sys, time
from pathlib import Path
from hashlib import sha256
import pandas as pd
import numpy as np
from team_tools.prepare_scenarios import prepare_pair
from team_tools import run_batch as rb
from team_tools.stage1_benchmark import BASE, git_bytes

root=Path(__file__).resolve().parent
scenario="building_0500/atlanta_4"
src=Path("data/generated/generated_dev")
receipt=src/"generation.json"
assert rb.sha256_bytes(receipt.read_bytes())=="683f30ecec83af1dd58d9b75693dec44b22723365b38368a53ea86471f843d61"
origin=src/"scenarios"/scenario
for name in ("config.gin","config.yaml","floor_plan.npy","zone_map.npy"):
    assert rb.sha256_bytes((origin/name).read_bytes())==json.loads(receipt.read_bytes())["files"][(origin/name).as_posix()]
git_bytes("diff","--exit-code",BASE,"--","smart_buildings","uv.lock","configs/benchmark_manifest.yaml")
numerics=rb.numeric_source_pin()
for script in (Path(__file__),root/"eval_engine.py",rb.REPO_ROOT/"uv.lock"):
    numerics[str(script)]=sha256(script.read_bytes()).hexdigest()
sources={
 "v2":(Path("team/submission/checkpoints/20261126-a-stage1-e2c9ae5.ipynb"),"e32f19fe81489325ccef34e321c2ff8e05e494a6658a627f08d96762114cfca6"),
 "composer":(root/"composer_v3_policy.py","bf2ba2d14ac70dd6295f53c2fa6f6cd018fafbcde038508e6fea98ca8cf1057d")
}
normalized=[]
for name,(nb,h) in sources.items():
    assert sha256(nb.read_bytes()).hexdigest()==h
    folder=root/name/"scenarios"
    prepare_pair(origin,folder/scenario)
    normalized.append((folder/scenario/"config.gin").read_text().replace(folder.as_posix(),"<scenario>"))
assert normalized[0]==normalized[1]
start=time.perf_counter()

def evaluate_one(name):
    nb,h=sources[name]
    out=root/name
    scenarios=out/"scenarios"
    pins={**numerics,**rb.scenario_input_pin(scenarios,[dict(building="building_0500",weather="atlanta_4")])}
    rb.atomic_write_json(out/"inputs.json",dict(policy_sha256=h,scenario=scenario,steps=8640,pins=pins,B05="OFF",B06="OFF",holdout_closed=True))
    clock=time.perf_counter()
    with (out/"run.log").open("x",encoding="utf-8") as log:
        cmd=[sys.executable,str(root/"eval_engine.py"),name,str(nb),h,str(out/"runtime.json"),
             "--policies","member_a","--scenarios-dir",str(scenarios),"--results-dir",str(out/"results"),
             "--buildings","building_0500","--weathers","atlanta_4","--steps","8640"]
        subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=3300,
           env={**os.environ,**rb.THREAD_LIMITS,"PYTHONPATH":str(Path.cwd()),"PYTHONHASHSEED":"0","PYTHONUNBUFFERED":"1"})
    summary,= (out/"results"/scenario).glob("*/summary.json")
    metrics=json.loads(summary.read_bytes())
    assert metrics["total_steps"]==8640 and sha256(nb.read_bytes()).hexdigest()==h
    rb.verify_numeric_pin(pins)
    csv=summary.with_name("reward_components.csv")
    frame=pd.read_csv(csv,float_precision="round_trip")
    assert len(frame)==8640 and frame.timestamp.is_unique and np.isfinite(frame[["agent_reward","normalized_productivity_regret","normalized_energy_cost","normalized_carbon_emission"]]).all().all()
    regret=-float(frame.normalized_productivity_regret.sum())
    assert np.isclose(regret,-metrics["total_normalized_productivity_regret"])
    assert np.isclose(frame.agent_reward.sum(),metrics["total_reward"])
    result=dict(loss=abs(metrics["total_reward"])/8640,regret=regret,
      cost=metrics["total_normalized_energy_cost"],carbon=metrics["total_normalized_carbon_emission"],
      summary_sha256=sha256(summary.read_bytes()).hexdigest(),csv_sha256=sha256(csv.read_bytes()).hexdigest(),
      wall_s=time.perf_counter()-clock,**json.loads((out/"runtime.json").read_bytes()))
    rb.atomic_write_json(out/"result.json",result)
    print(name,result,flush=True)
    return result,frame[["timestamp","total_occupancy"]]

with ThreadPoolExecutor(max_workers=2) as pool:
    (base,ta),(candidate,tb)=pool.map(evaluate_one,sources)
pd.testing.assert_frame_equal(ta,tb)
decision=dict(scenario=scenario,steps=8640,v2=base,composer=candidate,
  recommendation="WORTH_TRIAL_PENDING_TEAM" if candidate["loss"]<base["loss"] and candidate["regret"]<=base["regret"]*1.05 else "KEEP_V2",
  criterion="strictly lower loss, regret increase at most 5%; trial only", B05="OFF",B06="OFF",holdout_closed=True,wall_s=time.perf_counter()-start)
rb.atomic_write_json(root/"decision.json",decision)
print(json.dumps(decision,indent=2),flush=True)
