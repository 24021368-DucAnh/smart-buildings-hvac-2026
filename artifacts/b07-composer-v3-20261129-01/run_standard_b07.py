"""Corrected B07 pilot/full comparison; a scored pair requires exact steps."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
from pathlib import Path
from statistics import mean
import subprocess
import sys
import time

import numpy as np
import pandas as pd
from team_tools import run_batch as rb
from team_tools.benchmark import load_suite, scenario_key
from team_tools.dataset import digest
from team_tools.stage1_benchmark import BASE, STAGE1, git_bytes

ROOT=Path(__file__).resolve().parent
SOURCES={
    "v2": (rb.REPO_ROOT/"team/submission/checkpoints/20261126-a-stage1-e2c9ae5.ipynb",
           "e32f19fe81489325ccef34e321c2ff8e05e494a6658a627f08d96762114cfca6"),
    "composer": (ROOT/"composer_v3_policy.py",
                 "bf2ba2d14ac70dd6295f53c2fa6f6cd018fafbcde038508e6fea98ca8cf1057d"),
}
PILOT=("building_train_1/fairbanks_1","building_train_4/phoenix_8")
FLAGS=dict(B05="OFF",B06="OFF",holdout_closed=True)

def read(p):
    return json.loads(p.read_bytes())

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("pilot","full"))
    args=parser.parse_args()
    for source,h in SOURCES.values():
        assert digest(source)==h
    git_bytes("diff","--exit-code",BASE,"--","smart_buildings","uv.lock","configs/benchmark_manifest.yaml")
    _, pairs=load_suite(rb.DEFAULT_MANIFEST,"dev_small",rb.REPO_ROOT)
    assert len(pairs)==5
    if args.phase=="full":
        assert read(ROOT/"pilot/decision.json")["decision"]=="ADVANCE_TO_FULL"
    selected=[p for p in pairs if args.phase=="full" or scenario_key(p) in PILOT]
    steps=8640 if args.phase=="full" else 1152
    phase=ROOT/args.phase
    phase.mkdir()
    pins=rb.numeric_source_pin()
    for path in (Path(__file__),ROOT/"eval_engine.py",rb.DEFAULT_MANIFEST,rb.REPO_ROOT/"uv.lock"):
        pins[str(path)]=digest(path)
    start=time.perf_counter()

    def run(item):
        pair,mode=item
        path=scenario_key(pair)
        out=phase/pair["weather"]/mode
        out.mkdir(parents=True)
        source,h=SOURCES[mode]
        inputs={**pins,**rb.scenario_input_pin(rb.DEFAULT_SCENARIOS,[pair])}
        command=[sys.executable,str(ROOT/"eval_engine.py"),mode,str(source),h,str(out/"runtime.json"),
                 "--policies","member_a","--scenarios-dir",str(rb.DEFAULT_SCENARIOS),
                 "--results-dir",str(out/"results"),"--buildings",pair["building"],"--weathers",pair["weather"],"--steps",str(steps)]
        rb.atomic_write_json(out/"inputs.json",dict(pins=inputs,steps=steps,scenario=path,mode=mode,
          source_sha256=h,base_ref=STAGE1,**FLAGS))
        clock=time.perf_counter()
        with (out/"run.log").open("x",encoding="utf-8") as log:
            try:
                subprocess.run(command,cwd=rb.REPO_ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,
                    timeout=1800 if steps==8640 else 350,env={**os.environ,**rb.THREAD_LIMITS,
                    "PYTHONPATH":str(rb.REPO_ROOT),"PYTHONHASHSEED":"0","PYTHONUNBUFFERED":"1"})
            except (subprocess.SubprocessError, OSError) as error:
                rb.atomic_write_json(out/"failure.json",dict(error=str(error),wall_s=time.perf_counter()-clock))
                raise
        rb.verify_numeric_pin(inputs)
        assert digest(source)==h
        (summary,)= (out/"results"/path).glob("*/summary.json")
        data=read(summary)
        assert data["total_steps"]==steps
        csv=summary.with_name("reward_components.csv")
        frame=pd.read_csv(csv,float_precision="round_trip")
        cols=["agent_reward","normalized_productivity_regret","normalized_energy_cost","normalized_carbon_emission"]
        assert len(frame)==steps and frame.timestamp.is_unique and np.isfinite(frame[cols]).all().all()
        values=frame[cols].sum()
        assert math.isclose(values.agent_reward,data["total_reward"],abs_tol=1e-7)
        for key in cols[1:]:
            assert math.isclose(values[key],data["total_"+key],abs_tol=1e-7)
        result=dict(loss=abs(data["total_reward"])/steps,regret=-float(values[cols[1]]),
              cost=float(values[cols[2]]),carbon=float(values[cols[3]]),wall_s=time.perf_counter()-clock,
              **read(out/"runtime.json"),summary_sha256=digest(summary),csv_sha256=digest(csv))
        rb.atomic_write_json(out/"result.json",result)
        print(mode,path,result["loss"],result["regret"],flush=True)
        return result,frame[["timestamp","total_occupancy"]]

    work=[(pair,mode) for pair in selected for mode in SOURCES]
    if args.phase=="pilot":
        first=run(work[0])
        with ThreadPoolExecutor(max_workers=3) as pool:
            results=[first,*pool.map(run,work[1:])]
    else:
        with ThreadPoolExecutor(max_workers=5) as pool:
            results=list(pool.map(run,work))
    rows=[]
    for i,pair in enumerate(selected):
        (v2,left),(composer,right)=results[2*i:2*i+2]
        pd.testing.assert_frame_equal(left,right)
        rows.append(dict(scenario=scenario_key(pair),v2=v2,composer=composer))
    a=mean(row["v2"]["loss"] for row in rows)
    b=mean(row["composer"]["loss"] for row in rows)
    ok=b<a and all(
        row["composer"]["regret"] <= row["v2"]["regret"]*1.10+1e-9 and
        row["composer"]["loss"] <= row["v2"]["loss"]*1.10+1e-9 for row in rows)
    decision=dict(decision=("ADVANCE_TO_FULL" if ok else "STOP_AFTER_PILOT") if steps<8640 else "VERIFIED_FULL_DEV_SMALL",
        steps=steps,rows=rows,v2_mean=a,composer_mean=b,mean_gain=1-b/a,
        composer_wins=sum(row["composer"]["loss"]<row["v2"]["loss"] for row in rows),
        v2_worst=max(row["v2"]["loss"] for row in rows),composer_worst=max(row["composer"]["loss"] for row in rows),
        wall_s=time.perf_counter()-start,**FLAGS)
    rb.atomic_write_json(phase/"decision.json",decision)
    print(json.dumps(decision,indent=2),flush=True)

if __name__=="__main__":
    main()
