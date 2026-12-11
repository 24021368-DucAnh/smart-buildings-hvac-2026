"""Paired screen of the R20 target mechanism and one directional coast check."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np

from team.research.nmindui_20261209.earned_margin import Team3EarnedMarginPolicy
from team.research.nmindui_20261209.passive_reserve import Team3PassiveReservePolicy
from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy
from team_tools import pulse_realization as io
from team_tools.directional_buffer_pilot import accounting
from team_tools.upstream_factorial import CASES

POLICIES = {"r04": Team3FlowPreservingPressurePolicy, "r20": Team3EarnedMarginPolicy,
            "reserve": Team3PassiveReservePolicy}


def arm_run(out, arm, case):
    from smart_buildings import evaluate
    instances = []
    actions = []
    class Logged(POLICIES[arm]):
        def get_action(self, obs):
            action = super().get_action(obs)
            actions.append(np.concatenate([action["continuous_action"], action["discrete_action"]]))
            return action

    def factory(meta, action_spec):
        policy = Logged(meta, action_spec)
        instances.append(policy)
        return policy

    start, cpu = time.monotonic(), time.process_time()
    evaluate.POLICY_MAP = {arm: factory}
    building, weather = CASES[case].split("/")
    evaluate.main(["--policies", arm, "--scenarios-dir", str(out/"staged"), "--buildings", building,
                   "--weathers", weather, "--steps", "2016", "--results-dir", str(out/arm)])
    policy, = instances
    if policy.k != 2016 or len(actions) != 2016 or not np.isfinite(actions).all():
        raise ValueError("action contract failed")
    if policy.stats.get("guarded_steps", 0) or policy.sense_dead:
        raise ValueError("controller or occupancy guard activated")
    np.save(out/arm/"actions.npy", actions)
    io.write(out/arm/"child.json", dict(wall_s=time.monotonic()-start, cpu_s=time.process_time()-cpu,
             steps=policy.k, guards=0, diagnostics=policy.experiment_diagnostics()))


def run(out, case):
    start = time.monotonic()
    out.mkdir(parents=True, exist_ok=False)
    receipt = dict(status="STARTED", source=subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip(),
                   case=CASES[case], steps=2016, arm_budget_s=600, total_budget_s=1800,
                   workers=1, threads=1, retries=0)
    io.write(out/"receipt.json", receipt)
    try:
        if subprocess.check_output(["git","status","--porcelain","--untracked-files=no"]).strip():
            raise ValueError("dirty tracked files")
        io.CASE = CASES[case]
        source = io.source_pins()
        inputs, staged = io.stage(out)
        io.write(out/"pins.json", dict(source=source, inputs=inputs, staged=staged))
        metrics, children = {}, {}
        reference = None
        for arm in POLICIES:
            with (out/(arm+".log")).open("x") as log:
                subprocess.run([sys.executable,"-B","-m","team_tools.reserve_screen",str(out),"--case",case,
                                "--child",arm], check=True, timeout=min(600,1800-(time.monotonic()-start)),
                               env={**os.environ,**io.THREADS,"PYTHONHASHSEED":"0","MPLBACKEND":"Agg"},
                               stdout=log, stderr=subprocess.STDOUT)
            csv, = (out/arm).rglob("reward_components.csv")
            metrics[arm], frame = accounting(csv,json.loads(csv.with_name("summary.json").read_bytes()))
            labels = frame[["timestamp","total_occupancy"]]
            if reference is not None and not reference.equals(labels):
                raise ValueError("unpaired rows")
            reference = labels
            children[arm] = json.loads((out/arm/"child.json").read_bytes())
        if len({tuple(row["weights"]) for row in metrics.values()}) != 1:
            raise ValueError("objective mismatch")
        if source != io.source_pins() or any(io.digest(io.ROOT/p) != h for p,h in inputs.items()):
            raise ValueError("original inputs or source changed")
        if any(io.digest(out/p) != h for p,h in staged.items()):
            raise ValueError("staged inputs changed")
        base, parent, candidate = (metrics[a] for a in POLICIES)
        diff = candidate["loss"] - base["loss"]
        gain = -100*diff/base["loss"]
        comfort = candidate["weighted_comfort"] - base["weighted_comfort"]
        diag = children["reserve"]["diagnostics"]
        changed = int(np.any(np.load(out/"reserve/actions.npy") != np.load(out/"r20/actions.npy"),axis=1).sum())
        passed = diff <= 1e-7 and comfort <= 1e-6
        if case == "fairbanks":
            passed = (passed and gain >= .1 and changed > 0 and diag["restored_lower"]+diag["restored_upper"] > 0
                      and candidate["weighted_comfort"] < parent["weighted_comfort"])
        receipt.update(status="COMPLETE",gate="PASS" if passed else "STOP",metrics=metrics,children=children,
                       changed_steps_vs_r20=changed,gain_percent=gain,delta_comfort=comfort,delta_loss=diff)
    except BaseException as exc:
        receipt.update(status="FAILED",error=f"{type(exc).__name__}: {exc}")
        raise
    finally:
        receipt["wall_s"] = time.monotonic()-start
        receipt["files"] = {str(p.relative_to(out)):io.digest(p) for p in out.rglob("*") if p.is_file() and p.name!="receipt.json"}
        io.write(out/"receipt.json",receipt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--case",choices=CASES, default="fairbanks")
    parser.add_argument("--child",choices=POLICIES)
    args = parser.parse_args()
    if args.child:
        arm_run(args.output.resolve(),args.child,args.case)
    else:
        run(args.output.resolve(),args.case)
