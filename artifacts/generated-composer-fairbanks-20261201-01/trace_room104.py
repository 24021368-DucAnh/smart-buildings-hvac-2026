"""Trace room 104 and AHU 11 on saved logs, without advancing the simulator."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from check_cold_rooms import OUT, CASE, T, read, room_state, check_variant, evaluate, digest

paths={m:OUT/m/"results"/CASE/"member_a" for m in ("v2","composer")}
pair=read(OUT/"decision.json")
cold=read(OUT/"cold_room_receipt.json")
assert cold["decision_sha256"]==digest(OUT/"decision.json")
assert pair["steps"]==T and pair["B05"]==pair["B06"]=="OFF" and pair["holdout_closed"]
config=OUT/"v2/scenarios"/CASE/"config.gin"
env=evaluate.load_hybrid_environment(config)
env.metrics_path=None
try:
    ahus=[a.device_id() for a in env.building.simulator.hvac.air_handler.ahus]
finally:
    env.close()
slot=ahus.index("ahu_11")
frames={}
for mode,p in paths.items():
    assert digest(p/"reward_components.csv")==pair[mode]["csv_sha256"]
    assert digest(p/"timeseries.csv")==cold["timeseries_sha256"][mode]
    frames[mode]=pd.read_csv(p/"reward_components.csv",float_precision="round_trip")
ref=frames["v2"]
pd.testing.assert_frame_equal(ref[["timestamp","total_occupancy"]],frames["composer"][["timestamp","total_occupancy"]])
times=pd.to_datetime(ref.timestamp)
assert len(times)==T and times.is_unique and times.diff().iloc[1:].eq(pd.Timedelta(minutes=5)).all()
state=room_state(CASE,times,ref.total_occupancy)
occ,lower,_,cols,mapping,_=state
i,=[i for i,(room,*_) in enumerate(mapping) if room=="room_104"]
assert mapping[i]==("room_104","VAV_104","ahu_11")

data=pd.DataFrame(dict(end_time=times.iloc[:-1],room_occupants=occ[:-1,i],heating_band_K=lower[:-1,0]))
data["start_time"]=data.end_time-pd.Timedelta(minutes=5)
for mode,p in paths.items():
    _,_,proof=check_variant(p,frames[mode],state)
    assert proof["verified_row_count"]==8639
    trade=pd.read_csv(p/"timeseries.csv",usecols=["timestamp",cols[i]],float_precision="round_trip")
    ahu=pd.read_csv(p/"ahu_log.csv",float_precision="round_trip")
    assert pd.to_datetime(trade.timestamp).equals(times) and pd.to_datetime(ahu.timestamp).equals(times)
    run=ahu[f"ahu_run_cmds_{slot}"].to_numpy()[:-1]
    flow=ahu[f"ahu_flow_rates_{slot}"].to_numpy()[:-1]
    supply=ahu[f"ahu_supply_temps_{slot}"].to_numpy()[:-1]
    assert np.isin(run,[0,1]).all() and np.isfinite(flow).all() and (flow>=0).all()
    data[mode+"_room_K"]=trade[cols[i]].to_numpy()[1:].astype(np.float32).astype(float)
    data[mode+"_ahu_run"]=run
    data[mode+"_flow_m3_s"]=flow
    data[mode+"_supply_K"]=supply
    data[mode+"_outside_K"]=ahu.outside_air.to_numpy()[:-1]
assert np.array_equal(data.v2_outside_K,data.composer_outside_K)

def runs(mask):
    e=np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return list(zip(e[::2],e[1::2],strict=True))

occupied=data.room_occupants>0
for mode in paths:
    data[mode+"_occupied_cold"]=occupied & (data[mode+"_room_K"]<data.heating_band_K)
candidates=runs(data.composer_occupied_cold)
start,end=max(candidates,key=lambda x:x[1]-x[0])
assert (end-start)*5==480
window=data.iloc[start:end].copy()
with (OUT/"room104_ahu11_window.csv").open("x",encoding="utf8",newline="") as f:
    data.iloc[max(0,start-6):min(len(data),end+6)].to_csv(f,index=False)

def fmt(t):
    return str(t)

def summary(mode, frame):
    room=frame[mode+"_room_K"]
    cmd=frame[mode+"_ahu_run"].to_numpy()
    flow=frame[mode+"_flow_m3_s"]
    supply=frame[mode+"_supply_K"]
    prior=int(data[mode+"_ahu_run"].iloc[frame.index[0]-1]) if frame.index[0]>0 else 0
    edges=np.diff(np.r_[prior,cmd])
    return dict(
        room_start_K=float(room.iloc[0]),room_end_K=float(room.iloc[-1]),room_min_K=float(room.min()),
        room_mean_K=float(room.mean()),room_cold_minutes=int(frame[mode+"_occupied_cold"].sum()*5),
        cold_degree_hours=float((frame.heating_band_K-room).clip(lower=0).sum()/12),
        on_minutes=int(cmd.sum()*5),rising=int((edges==1).sum()),falling=int((edges==-1).sum()),
        max_off_minutes=int(max((b-a for a,b in runs(cmd==0)),default=0)*5),
        mean_flow_m3_s=float(flow.mean()),total_air_m3=float(flow.sum()*300),
        mean_flow_on_m3_s=float(flow[cmd==1].mean()) if cmd.any() else None,
        mean_sat_on_K=float(supply[cmd==1].mean()) if cmd.any() else None,
        run_blocks=[dict(start=fmt(frame.iloc[a].start_time),end=fmt(frame.iloc[b-1].end_time),minutes=int((b-a)*5)) for a,b in runs(cmd==1)],
        mean_outside_K=float(frame[mode+"_outside_K"].mean()),
    )
delta=data.composer_room_K-data.v2_room_K
periods={}
for h in range(0,len(window),12):
    short=window.iloc[h:h+12]
    periods[fmt(short.iloc[0].start_time)]={m:summary(m,short) for m in paths}
record=dict(scenario=CASE,room="room_104",vav="VAV_104",ahu="ahu_11",ahu_log_suffix=slot,temperature_csv_col=cols[i],
    window=dict(start=fmt(window.iloc[0].start_time),first_sample=fmt(window.iloc[0].end_time),
                end=fmt(window.iloc[-1].end_time),minutes=480,bands_K=sorted(window.heating_band_K.unique().tolist())),
    by_mode={m:summary(m,window) for m in paths},
    preceding_30m={m:summary(m,data.iloc[start-6:start]) for m in paths},
    hourly=periods, composer_minus_v2_K=dict(min=float(delta.iloc[start:end].min()),max=float(delta.iloc[start:end].max()),mean=float(delta.iloc[start:end].mean())),
    v2_cold_runs_in_window=[dict(start=fmt(window.iloc[a].start_time),end=fmt(window.iloc[b-1].end_time),minutes=int((b-a)*5)) for a,b in runs(window.v2_occupied_cold)],
    log_sha256={m:{n:digest(p/n) for n in ("ahu_log.csv","timeseries.csv","reward_components.csv")} for m,p in paths.items()},
    simulator_steps=0,B05="OFF",B06="OFF",holdout_closed=True)
with (OUT/"room104_ahu11_trace.json").open("x",encoding="utf8") as f:
    json.dump(record,f,indent=2,allow_nan=False)
print(json.dumps({k:v for k,v in record.items() if k not in ("hourly","log_sha256")},indent=2))
print(window[["end_time","v2_room_K","composer_room_K","v2_ahu_run","composer_ahu_run","v2_flow_m3_s","composer_flow_m3_s"]].iloc[::12].to_string(index=False))
