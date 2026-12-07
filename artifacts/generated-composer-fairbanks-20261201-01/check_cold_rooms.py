"""Compare room-hours below heating setpoint from saved official logs."""
import ast
import json
import math
from pathlib import Path
import numpy as np
import pandas as pd
from smart_buildings import evaluate
from team_tools.dataset import digest

ROOT=Path.cwd()
OUT=Path(__file__).resolve().parent
CASE="building_0501/fairbanks_3"
T=8640

# Reuse the audited B05 observation phase and occupancy reconstruction.
audit=ROOT/"artifacts/b05-room-regret-devsmall-20261127-01/audit.py"
tree=ast.parse(audit.read_bytes())
source={n.name:ast.get_source_segment(audit.read_text(encoding="utf8"),n) for n in tree.body if isinstance(n,ast.FunctionDef)}
original='suite.rb.DEFAULT_SCENARIOS / scenario / "config.gin"'
replacement='OUT / "v2/scenarios" / scenario / "config.gin"'
assert source["room_state"].count(original)==1
for name in ("room_state","check_variant"):
    code=source[name].replace(original,replacement)
    if name=="room_state":
        code=code.replace("    env.reset(seed=0)","    env.metrics_path = None\n    env.reset(seed=0)")
        code=code.replace("    return occ, lower, upper, columns, mapping, knee","    env.close()\n    return occ, lower, upper, columns, mapping, knee")
    exec(compile(code,audit.name,"exec"),globals())

def read(path):
    return json.loads(path.read_bytes())

def longest(mask):
    boundaries=np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return int((boundaries[1::2]-boundaries[::2]).max(initial=0))*5

def summarize(temps, lower, occupied, mapping):
    cold=lower-temps
    mask=cold>0
    deficit=np.maximum(cold,0)
    rows=[]
    for i,(room,vav,ahu) in enumerate(mapping):
        is_occ=occupied[:,i]
        rows.append(dict(room=room,vav=vav,ahu=ahu,under_hours=float(mask[:,i].sum()/12),
             occupied_under_hours=float((mask[:,i]&is_occ).sum()/12),
             occupied_under_0p05k_hours=float(((cold[:,i]>.05)&is_occ).sum()/12),
             occupied_degree_hours=float((deficit[:,i]*is_occ).sum()/12),
             longest_occupied_cold_minutes=longest(mask[:,i]&is_occ)))
    return rows

if __name__=="__main__":
    decision=read(OUT/"decision.json")
    assert decision["scenario"]==CASE and decision["steps"]==T and decision["holdout_closed"]
    paths={mode:OUT/mode/"results"/CASE/"member_a" for mode in ("v2","composer")}
    logs={}
    for mode,p in paths.items():
        log=p/"reward_components.csv"
        assert digest(log)==decision[mode]["csv_sha256"]
        logs[mode]=pd.read_csv(log,float_precision="round_trip")
    ref=logs["v2"]
    for m in logs:
        pd.testing.assert_frame_equal(ref[["timestamp","total_occupancy"]],logs[m][["timestamp","total_occupancy"]])
    times=pd.to_datetime(ref.timestamp)
    assert len(times)==T and times.diff().iloc[1:].eq(pd.Timedelta(minutes=5)).all()
    state=room_state(CASE,times,ref.total_occupancy)
    occupancy,lower,_,cols,mapping,_=state
    summaries,rows={},{}
    trace_hash={}
    for mode,p in paths.items():
        _,_,proof=check_variant(p,logs[mode],state)
        assert proof["verified_row_count"]==T-1
        trace=p/"timeseries.csv"
        trace_hash[mode]=digest(trace)
        temp=pd.read_csv(trace,usecols=cols,float_precision="round_trip")[cols].to_numpy()[1:].astype(np.float32).astype(float)
        assert np.isfinite(temp).all()
        rows[mode]=summarize(temp,lower[:-1],occupancy[:-1]>0,mapping)
        summary={key:sum(row[key] for row in rows[mode]) for key in
                 ("under_hours","occupied_under_hours","occupied_under_0p05k_hours","occupied_degree_hours")}
        summary["max_contiguous_occupied_cold_minutes"]=max(row["longest_occupied_cold_minutes"] for row in rows[mode])
        summary["regret_reconstruction"]=proof
        summaries[mode]=summary
    both=pd.DataFrame(rows["v2"]).merge(pd.DataFrame(rows["composer"]),on=["room","vav","ahu"],suffixes=("_v2","_composer"),validate="one_to_one")
    for key in ("under_hours","occupied_under_hours","occupied_degree_hours","longest_occupied_cold_minutes"):
        both[key+"_delta"]=both[key+"_composer"]-both[key+"_v2"]
    both.sort_values("occupied_under_hours_delta",ascending=False).to_csv(OUT/"cold_by_room.csv",index=False,mode="x")
    final=dict(scenario=CASE,benchmark_steps=T,measured_room_steps=T-1,rooms=len(mapping),
        measurement="Room hours sum over rooms. Occupied means per-room occupancy > 0. Terminal step lacks next temperature.",
        heating_setpoints_K=sorted(set(lower[:,0])),timeseries_sha256=trace_hash,
        summaries=summaries, decision_sha256=digest(OUT/"decision.json"),B05="OFF",B06="OFF",holdout_closed=True)
    with (OUT/"cold_room_receipt.json").open("x",encoding="utf8") as f:
        json.dump(final,f,indent=2,allow_nan=False)
    print(json.dumps(final,indent=2))
    print(both.sort_values("occupied_under_hours_delta",ascending=False)[["room","ahu","occupied_under_hours_delta","occupied_degree_hours_delta","longest_occupied_cold_minutes_delta"]].head(6).to_string(index=False))
