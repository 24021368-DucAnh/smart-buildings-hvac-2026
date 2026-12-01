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
scenario="building_0501/fairbanks_3"
src=Path("data/generated/generated_dev")
receipt=src/"generation.json"
assert rb.sha256_bytes(receipt.read_bytes())=="683f30ecec83af1dd58d9b75693dec44b22723365b38368a53ea86471f843d61"
origin=src/"scenarios"/scenario
for name in ("config.gin","config.yaml","floor_plan.npy","zone_map.npy"):
    assert rb.sha256_bytes((origin/name).read_bytes())==json.loads(receipt.read_bytes())["files"][(origin/name).as_posix()]
git_bytes("diff","--exit-code",BASE,"--","smart_buildings","uv.lock","configs/benchmark_manifest.yaml")
numerics=rb.numeric_source_pin()
for script in (Path(__file__),root/"eval_notebook.py",rb.REPO_ROOT/"uv.lock"):
    numerics[str(script)]=sha256(script.read_bytes()).hexdigest()
notebooks={"ablation":(root/"ablation_local.ipynb","39efb6b7c1a7df224a4bebdb0fe9a79777d2c739e69269a427a4fee008adf4a0")}
normalized=[]
for name,(nb,h) in notebooks.items():
    assert sha256(nb.read_bytes()).hexdigest()==h
    folder=root/name/"scenarios"
    prepare_pair(origin,folder/scenario)
    normalized.append((folder/scenario/"config.gin").read_text().replace(folder.as_posix(),"<scenario>"))
original_dir=Path("artifacts/generated-composer-fairbanks-20261201-01/composer/scenarios").resolve()
old_cfg=(original_dir/scenario/"config.gin").read_text().replace(original_dir.as_posix(),"<scenario>")
assert normalized[0]==old_cfg
for filename in ("floor_plan.npy","zone_map.npy","config.yaml"):
    assert sha256((root/"ablation/scenarios"/scenario/filename).read_bytes()).digest()==sha256((original_dir/scenario/filename).read_bytes()).digest()
start=time.perf_counter()

def evaluate_one(name):
    nb,h=notebooks[name]
    out=root/name
    scenarios=out/"scenarios"
    pins={**numerics,**rb.scenario_input_pin(scenarios,[dict(building="building_0501",weather="fairbanks_3")])}
    rb.atomic_write_json(out/"inputs.json",dict(notebook_sha256=h,scenario=scenario,steps=8640,pins=pins,B05="OFF",B06="OFF",holdout_closed=True))
    clock=time.perf_counter()
    with (out/"run.log").open("x",encoding="utf-8") as log:
        cmd=[sys.executable,str(root/"eval_notebook.py"),str(nb),h,str(out/"runtime.json"),
             "--policies","member_a","--scenarios-dir",str(scenarios),"--results-dir",str(out/"results"),
             "--buildings","building_0501","--weathers","fairbanks_3","--steps","8640"]
        subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=3300,
           env={**os.environ,**rb.THREAD_LIMITS,"PYTHONPATH":str(Path.cwd()),"PYTHONHASHSEED":"0","PYTHONUNBUFFERED":"1"})
    summary,= (out/"results"/scenario).glob("*/summary.json")
    metrics=json.loads(summary.read_bytes())
    assert metrics["total_steps"]==8640 and sha256(nb.read_bytes()).hexdigest()==h
    rb.verify_numeric_pin(pins)
    csv=summary.with_name("reward_components.csv")
    frame=pd.read_csv(csv,float_precision='round_trip')
    assert len(frame)==8640 and frame.timestamp.is_unique and np.isfinite(frame.agent_reward).all()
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

ablation,new_clock=evaluate_one("ablation")
old=Path("artifacts/generated-composer-fairbanks-20261201-01")
old_decision=json.loads((old/"decision.json").read_bytes())
assert old_decision["scenario"]==scenario and old_decision["steps"]==8640
folder=old/"composer/results"/scenario/"member_a"
parent=old_decision["composer"]
old_csv=folder/"reward_components.csv"
assert sha256(old_csv.read_bytes()).hexdigest()==parent["csv_sha256"]
assert sha256((folder/"summary.json").read_bytes()).hexdigest()==parent["summary_sha256"]
pd.testing.assert_frame_equal(pd.read_csv(old_csv)[["timestamp","total_occupancy"]],new_clock)
receipt=dict(scenario=scenario,steps=8640,composer=parent,ablation=ablation,
    composer_decision_sha256=sha256((old/"decision.json").read_bytes()).hexdigest(),
    reused_original_run=True,B05="OFF",B06="OFF",holdout_closed=True,wall_s=time.perf_counter()-start)
rb.atomic_write_json(root/"decision.json",receipt)
print(json.dumps(receipt,indent=2),flush=True)
