"""Reconcile saved trajectories and measure the original cold window."""
from importlib.util import spec_from_file_location,module_from_spec
import json
from pathlib import Path
import numpy as np
import pandas as pd
from team_tools.dataset import digest
from smart_buildings import evaluate

OUT=Path(__file__).resolve().parent
PREV=OUT.parent/"generated-composer-fairbanks-20261201-01"
spec=spec_from_file_location("cold_analysis",PREV/"check_cold_rooms.py")
audit=module_from_spec(spec)
spec.loader.exec_module(audit)
CASE=audit.CASE
T=8640

def read(p):
    return json.loads(p.read_bytes())

def profile(temp,low,occ,ahu,slot,mask):
    deficit=np.maximum(low-temp,0)
    below=(temp<low)&occ
    run=ahu[f"ahu_run_cmds_{slot}"].to_numpy()[:-1]
    flow=ahu[f"ahu_flow_rates_{slot}"].to_numpy()[:-1]
    assert np.isfinite(flow).all() and np.isin(run,[0,1]).all()
    selected_run=run[mask]
    return dict(room_min_K=float(temp[mask].min()),room_mean_K=float(temp[mask].mean()),
        room_first_end_step_K=float(temp[mask][0]),room_last_end_step_K=float(temp[mask][-1]),
        below_minutes=int(below[mask].sum())*5,
        degree_hours=float((deficit[mask]*occ[mask]).sum()/12),
        longest_contiguous_below_minutes=audit.longest(below[mask]),
        ahu_on_minutes=int(selected_run.sum())*5,ahu_switches=int(np.count_nonzero(np.diff(selected_run))),
        ahu_mean_flow_m3_s=float(flow[mask].mean()),ahu_total_flow_m3=float(flow[mask].sum()*300))

def main():
    d=read(OUT/"decision.json")
    ref=read(PREV/"decision.json")
    proof=read(PREV/"room104_ahu11_trace.json")
    assert d["composer"]==ref["composer"] and d["steps"]==T and d["B05"]==d["B06"]=="OFF"
    paths={"composer":PREV/"composer/results"/CASE/"member_a","ablation":OUT/"ablation/results"/CASE/"member_a"}
    logs={}
    for mode,p in paths.items():
        f=p/"reward_components.csv"
        assert digest(f)==d[mode]["csv_sha256"]
        logs[mode]=pd.read_csv(f,float_precision="round_trip")
    pd.testing.assert_frame_equal(logs["composer"][["timestamp","total_occupancy"]],logs["ablation"][["timestamp","total_occupancy"]])
    timeline=pd.to_datetime(logs["composer"].timestamp)
    state=audit.room_state(CASE,timeline,logs["composer"].total_occupancy)
    occ,lower,_,columns,mapping,_=state
    i=mapping.index(("room_104","VAV_104","ahu_11"))
    slot=proof["ahu_log_suffix"]
    assert columns[i]==proof["temperature_csv_col"]
    win=proof["window"]
    end_times=timeline.iloc[:-1]
    window=((end_times>pd.Timestamp(win["start"]))&(end_times<=pd.Timestamp(win["end"]))).to_numpy()
    assert window.sum()==96 and (occ[:-1,i][window]>0).all()
    series=pd.DataFrame(dict(end_time=end_times,occupied=occ[:-1,i]>0,heating_setpoint_K=lower[:-1,0]))
    result={}
    for mode,path in paths.items():
        _,_,rebuild=audit.check_variant(path,logs[mode],state)
        assert rebuild["verified_row_count"]==T-1 and rebuild["max_rebuild_error"]<=1e-10
        t=path/"timeseries.csv"
        temp=pd.read_csv(t,usecols=[columns[i]],float_precision="round_trip").to_numpy()[1:,0].astype(np.float32).astype(float)
        assert np.isfinite(temp).all()
        ahu=pd.read_csv(path/"ahu_log.csv",float_precision="round_trip")
        assert pd.to_datetime(ahu.timestamp).equals(timeline)
        full=profile(temp,lower[:-1,0],occ[:-1,i]>0,ahu,slot,np.ones(T-1,dtype=bool))
        local=profile(temp,lower[:-1,0],occ[:-1,i]>0,ahu,slot,window)
        if mode=="composer":
            base=proof["by_mode"][mode]
            assert local["below_minutes"]==base["room_cold_minutes"]
            np.testing.assert_allclose([local["room_mean_K"],local["ahu_mean_flow_m3_s"]],
                                       [base["room_mean_K"],base["mean_flow_m3_s"]],atol=1e-10,rtol=0)
        series[mode+"_room_K"]=temp
        series[mode+"_ahu_on"]=ahu[f"ahu_run_cmds_{slot}"].to_numpy()[:-1]
        series[mode+"_ahu_flow_m3_s"]=ahu[f"ahu_flow_rates_{slot}"].to_numpy()[:-1]
        result[mode]=dict(full=full,original_8h=local,loss=d[mode]["loss"],regret=d[mode]["regret"],
                          reward_phase_verified=8639,timeseries_sha256=digest(t),ahu_log_sha256=digest(path/"ahu_log.csv"))
    series[window].to_csv(OUT/"room104_original_window.csv",index=False,mode="x")
    result=dict(case=CASE,window=win,policies=result,decision_sha256=digest(OUT/"decision.json"),
              isolation_sha256=digest(OUT/"isolation_replay.json"),V2_main=True,B05="OFF",B06="OFF",holdout_closed=True)
    with (OUT/"room104_comparison.json").open("x",encoding="utf8") as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2),flush=True)

if __name__=="__main__":
    main()
