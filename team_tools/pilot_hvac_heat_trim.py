"""Test cold comfort trim without changing warm dispatch or plant settings."""

import argparse
from contextlib import ExitStack
from dataclasses import asdict, is_dataclass
from datetime import datetime, tzinfo
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
from unittest.mock import patch

import numpy as np

from team_tools import pilot_hvac_generated_unified as gen
from team_tools import pilot_hvac_readback as pilot
from team_tools.hvac_heat_trim import HeatTrimPolicy
from team_tools.hvac_unified_policy import UnifiedDispatchPolicy
from team_tools import hvac_adaptive_policy as adaptive
from team_tools import pilot_hvac_isolation as isolation
from team_tools import run_batch as rb
from team_tools.build_kaggle_heat_trim import SOURCES
from team_tools.dataset import digest


DIAGNOSTIC_WINDOWS = {
    "FAIRBANKS": ("building_train_1/fairbanks_1", "2023-01-11 17:00", 0, 288),
    "PHOENIX": ("building_train_4/phoenix_8", "2023-11-20 05:00", 0, 288),
}
BUDGET_SECONDS = 600
THREAD_VARIABLES = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                    "NUMEXPR_NUM_THREADS", "NUMBA_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")


def unavailable(reason):
    return {"status": "unavailable", "reason": reason}


def snapshot(value):
    """Detach trace values before the next policy or tracker mutation."""
    if is_dataclass(value):
        return snapshot(asdict(value))
    if isinstance(value, np.ndarray):
        return snapshot(value.tolist())
    if isinstance(value, np.generic):
        return snapshot(value.item())
    if isinstance(value, dict):
        return {str(k): snapshot(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [snapshot(v) for v in value]
    if isinstance(value, float) and not np.isfinite(value):
        return unavailable("non-finite source value: " + str(value))
    if isinstance(value, datetime) or hasattr(value, "isoformat"):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, tzinfo):
        return str(value)
    if value is None or isinstance(value, (str, bool, int, float)):
        return value
    return unavailable("unsupported snapshot type: " + type(value).__name__)


class HeatTrimTrace:
    """Driver-only observer; the wrapped engine retains all control state."""

    def __init__(self, engine, metadata, output, clock=None):
        self.engine = engine
        self.metadata = metadata
        self.output = output
        self.clock = clock or (lambda: unavailable("no tracker clock supplied"))
        self.step = 0
        self.plans = []
        self.branch_inputs = {}

    def __getattr__(self, name):
        return getattr(self.engine, name)

    def emit(self, event, **values):
        self.output.write(json.dumps(snapshot(dict(event=event, step=self.step, **values)),
                                     allow_nan=False) + "\n")
        self.output.flush()

    def rooms(self, obs):
        result = []
        normal = self.engine.normal
        for ctrl, temps, bands, *_ in normal.layouts:
            source_rooms = self.metadata["ahu_zone_assignments"][ctrl["ahu_id"]]
            for (vav, _, actions), temp, (low, high) in zip(ctrl["zones"], temps, bands, strict=True):
                matches = [r for r in source_rooms if r.replace("room_", "VAV_") == vav]
                band = [obs[i] if i is not None else unavailable("band sensor absent")
                        for i in (low, high)]
                temperature = (obs[temp] * normal.zone_air_temperature_sensor_std
                               + normal.zone_air_temperature_sensor_mean)
                valid_band = low is not None and high is not None
                gap = (max(float(band[0] - temperature), 0.)
                       + max(float(temperature - band[1]), 0.) if valid_band else
                       unavailable("original band sensor absent"))
                result.append(dict(room=matches[0] if len(matches) == 1 else
                                   unavailable("room mapping is missing or ambiguous"),
                                   vav=vav, ahu=ctrl["ahu_id"], temperature_K=temperature,
                                   band_K=band, band_gap_K=gap,
                                   temperature_index=temp, band_indices=(low, high),
                                   action_indices=actions))
        return snapshot(result)

    def diagnostics(self):
        result = {}
        fields = ("fallback_steps", "prediction_error_sum", "prediction_samples",
                  "actual_thermal_sum", "expected_thermal_sum")
        for name in ("normal", "cold"):
            branch = getattr(self.engine, name)
            result[name] = dict(active=branch is self.engine.active, **{
                key: getattr(branch, key, unavailable("not exposed by " + type(branch).__name__))
                for key in fields})
        return snapshot(result)

    def _planner(self, name, original, *args, **kwargs):
        keys = (("zone_K", "projected_K", "gain_K_per_kW", "low_K", "high_K",
                 "design_flow_m3_s", "outside_K", "water_K") if name == "normal" else
                ("zone_K", "demand_kW", "design_flow_m3_s", "outside_K"))
        record = snapshot(dict(branch=name, layout_index=len(self.plans),
                               inputs=dict(zip(keys, args, strict=True)), options=kwargs))
        if name == "cold":
            for key in ("projected_K", "gain_K_per_kW", "weights"):
                record["inputs"][key] = unavailable("extreme planner does not receive this field")
        self.plans.append(record)
        try:
            plan = original(*args, **kwargs)
        except BaseException as error:
            record["error"] = repr(error)
            raise
        record["estimated_output"] = snapshot(plan)
        return plan

    def _branch(self, name, original, obs):
        self.branch_inputs[name] = self.rooms(obs)
        return original(obs)

    def get_action(self, obs):
        self.plans = []
        self.branch_inputs = {}
        before = snapshot(self.engine.trim)
        diagnostics = self.diagnostics()
        original_rooms = self.rooms(obs)
        with ExitStack() as hooks:
            for name in ("normal", "cold"):
                branch = getattr(self.engine, name)
                original = branch.get_action
                hooks.enter_context(patch.object(branch, "get_action",
                    lambda data, n=name, f=original: self._branch(n, f, data)))
            planner = self.engine.normal.plan_air_handler
            hooks.enter_context(patch.object(self.engine.normal, "plan_air_handler",
                lambda *a, **kw: self._planner("normal", planner, *a, **kw)))
            cold_planner = adaptive.plan_air_handler
            hooks.enter_context(patch.object(adaptive, "plan_air_handler",
                lambda *a, **kw: self._planner("cold", cold_planner, *a, **kw)))
            try:
                action = self.engine.get_action(obs)
            except BaseException as error:
                self.emit("decision_failed", error=repr(error), planner_calls=self.plans)
                raise
        mode = self.engine.active_mode
        active = "cold" if mode == "extreme" else "normal"
        self.emit("decision", timestamp_before=self.clock(), observation_before=obs,
                  observation_dtype=str(obs.dtype),
                  original_rooms=original_rooms, trim_before_K=before,
                  trim_after_K=self.engine.trim, active_mode=mode,
                  branch_rooms_after_trim=self.branch_inputs,
                  fallback=diagnostics[active]["fallback_steps"] <
                           self.diagnostics()[active]["fallback_steps"],
                  branch_diagnostics_before=diagnostics,
                  branch_diagnostics_after=self.diagnostics(),
                  interventions=self.engine.interventions, planner_calls=self.plans,
                  planner_status="captured" if self.plans else
                      unavailable("active branch returned without calling its planner"),
                  raw_action=action, raw_action_dtypes={k: str(v.dtype) for k, v in action.items()},
                  hws_command_indices=dict(temperature=self.engine.normal.water_temp_idx,
                                           pressure=self.engine.normal.water_pressure_idx,
                                           run=self.engine.normal.water_discrete_idx),
                  hws_commands=self.hws_commands(action),
                  readback_before=self.readbacks(obs))
        return action

    def hws_commands(self, action):
        branch = self.engine.normal
        result = {"run": action["discrete_action"][branch.water_discrete_idx]}
        for name, index, field in (
                ("temperature", branch.water_temp_idx, "supply_water_temperature_setpoint"),
                ("pressure", branch.water_pressure_idx, "differential_pressure_setpoint")):
            if index is None:
                result[name] = unavailable("HWS action slot absent")
                continue
            command = action["continuous_action"][index]
            norm = self.metadata.get("action_normalization_metadata", {}).get(field)
            native = unavailable("action normalizer absent for " + field)
            if norm is not None:
                lo, hi = norm["min_normalized_value"], norm["max_normalized_value"]
                if hi != lo:
                    native = (norm["min_native_value"] + (command - lo) / (hi - lo)
                              * (norm["max_native_value"] - norm["min_native_value"]))
                else:
                    native = unavailable("degenerate action normalizer for " + field)
            result[name] = dict(index=index, normalized=command, native=native)
        return snapshot(result)

    def readbacks(self, obs):
        fields = self.metadata["observation_field_names"]
        values = {field: obs[i] for i, field in enumerate(fields)
                  if "hws_" in field or "flowrate_sensor" in field or "percentage_command" in field
                  or "static_pressure_sensor" in field or "supervisor_run_command" in field}
        return values or unavailable("no matching readback fields in observation metadata")

    def transition(self, action, obs, reward, tracker, timestamp_before):
        self.emit("transition", timestamp_before=timestamp_before,
                  timestamp_after=tracker.timestamps[-1], observation_after=obs,
                  validated_action=action, readback_after=self.readbacks(obs),
                  original_rooms_after=self.rooms(obs), official_reward=reward,
                  tracker_posthoc=dict(reward_components=tracker.reward_components[-1],
                                      zone_temps_K=tracker.zone_temps[-1],
                                      ahu=tracker.ahu_log[-1]))
        self.step += 1


def run_diagnostic_case(case, folder):
    """Reuse the existing arm loop; attach observation only inside this process."""
    scenario, start, warmup, steps = DIAGNOSTIC_WINDOWS[case]
    folder.mkdir(parents=True, exist_ok=False)
    source_dir = rb.DEFAULT_SCENARIOS / scenario
    config = folder / "dev_window.gin"
    text, count = re.subn(r"(?m)^start_timestamp = '[^']+'$",
                          f"start_timestamp = '{start}'",
                          (source_dir / "config.gin").read_text(encoding="utf-8"))
    if count != 1:
        raise ValueError("Missing or ambiguous start timestamp")
    config.write_text(text, encoding="utf-8")
    pair = dict(zip(("building", "weather"), scenario.split("/"), strict=True))
    pins = {**rb.numeric_source_pin(),
            **rb.scenario_input_pin(rb.DEFAULT_SCENARIOS, [pair]),
            **{str(rb.REPO_ROOT / p): digest(rb.REPO_ROOT / p) for p in SOURCES}}
    for path in (Path(__file__), Path(isolation.__file__), config, rb.DEFAULT_MANIFEST,
                 rb.REPO_ROOT / "uv.lock"):
        pins[str(path.resolve())] = digest(path)
    rb.atomic_write_json(folder / "inputs.json", dict(
        scenario=scenario, start=start, warmup=warmup, steps=steps,
        initialization="reset at selected timestamp; no carried episode state",
        source_revision=rb.git_value("rev-parse", "HEAD"),
        merge_head=rb.git_value("rev-parse", "MERGE_HEAD"), pins=pins,
        threads={key: os.environ.get(key) for key in THREAD_VARIABLES},
        units=dict(observation="metadata normalization; band sensors K",
                   trim="K", original_band_gap="K, unweighted excursion",
                   planner="field suffixes and AirPlan: K, Pa, m3/s, kW, fraction",
                   readback="policy-visible observation scale; use metadata normalizer",
                   action="normalized command; indices and normalizers in metadata",
                   hws="temperature native K; pressure native units from config",
                   tracker="posthoc diagnostics, never inference inputs"),
        limitations=["Cold planner has no projected/gain/weight arguments",
                     "Estimated heat/power is not measured plant output",
                     "normal.actual_thermal_sum is a readback-based heat estimate, not a meter",
                     "Planner reheat fraction precedes cold-branch water-pressure inversion",
                     "Original-band gap is not the occupancy-weighted official comfort metric"],
    ))
    holder = {}
    tracker_class = isolation.evaluate.SimulationTracker

    class TracedTracker(tracker_class):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            holder["tracker"] = self

        def step(self, action):
            before = self.env.building.current_timestamp
            result = super().step(action)
            holder["observer"].transition(action, result[0], result[1], self, before)
            return result

    with (folder / "trace.jsonl").open("x", encoding="utf-8") as stream:
        def initialize(meta, spec):
            engine = HeatTrimPolicy(meta, spec)
            observer = HeatTrimTrace(engine, meta, stream,
                                     lambda: holder["tracker"].env.building.current_timestamp)
            holder["observer"] = observer
            rb.atomic_write_json(folder / "metadata.json", snapshot(dict(
                metadata=meta, action_spec={k: dict(shape=v.shape, dtype=str(v.dtype),
                    minimum=v.low, maximum=v.high) for k, v in spec.items()},
                observation_dtype=str(holder["tracker"].last_obs.dtype)
                if hasattr(holder["tracker"], "last_obs") else unavailable("reset follows initialization"),
            )))
            return observer

        try:
            with (patch.object(isolation, "TeamHVACResearchPolicy", initialize),
                  patch.object(isolation.evaluate, "SimulationTracker", TracedTracker)):
                result, _ = isolation.run_arm(folder, config, source_dir, warmup, steps, "heat_trim")
            rb.verify_numeric_pin(pins)
            observer = holder["observer"]
            result["branch_diagnostics"] = observer.diagnostics()
            result["fallback_steps"] = observer.engine.fallback_steps
            rb.atomic_write_json(folder / "results.json", snapshot(dict(
                status="DIAGNOSTIC_ONLY", row=result)))
        except BaseException as error:
            rb.atomic_write_json(folder / "failure.json", dict(
                status="FAILED_OR_INTERRUPTED", error=repr(error),
                completed_steps=holder["observer"].step if "observer" in holder else 0))
            raise


def diagnostic_batch(output):
    """One shared wall deadline includes both sequential subprocesses and setup."""
    started = time.monotonic()
    output.mkdir(parents=True, exist_ok=False)
    receipt = dict(status="RUNNING", budget_wall_s=BUDGET_SECONDS, cases={})
    process = None
    try:
        for case in DIAGNOSTIC_WINDOWS:
            remaining = BUDGET_SECONDS - (time.monotonic() - started)
            folder = output / case.lower()
            row = dict(status="RUNNING", output=str(folder))
            receipt["cases"][case] = row
            rb.atomic_write_json(output / "batch.json", receipt)
            if remaining <= 0:
                raise subprocess.TimeoutExpired(case, BUDGET_SECONDS)
            env = {**os.environ, **{key: "1" for key in THREAD_VARIABLES},
                   "PYTHONDONTWRITEBYTECODE": "1", "MPLBACKEND": "Agg",
                   "MPLCONFIGDIR": str(output / ".matplotlib"),
                   "NUMBA_CACHE_DIR": str(output / ".numba-cache")}
            with (output / (case.lower() + ".log")).open("xb") as log:
                process = subprocess.Popen(
                    [sys.executable, "-B", "-m", "team_tools.pilot_hvac_heat_trim",
                     "--diagnostic-case", case, "--output", str(folder)],
                    cwd=rb.REPO_ROOT, env=env, stdout=log, stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
                remaining = max(0., BUDGET_SECONDS - (time.monotonic() - started))
                code = process.wait(timeout=remaining)
            process = None
            row.update(status="SUCCEEDED" if code == 0 else "FAILED", exit_code=code)
            if code:
                raise RuntimeError(f"Diagnostic {case} exited {code}")
        receipt["status"] = "DIAGNOSTIC_ONLY"
    except BaseException as error:
        if process is not None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
        status = "TIMED_OUT" if isinstance(error, subprocess.TimeoutExpired) else "FAILED_OR_INTERRUPTED"
        row["status"] = receipt["status"] = status
        receipt["error"] = repr(error)
        folder.mkdir(parents=True, exist_ok=True)
        rb.atomic_write_json(folder / "supervisor_failure.json", dict(
            status=status, error=repr(error),
            partial_trace_preserved=(folder / "trace.jsonl").is_file()))
        raise
    finally:
        receipt["wall_s"] = time.monotonic() - started
        rb.atomic_write_json(output / "batch.json", receipt)


def main():
    if "--diagnostic" in sys.argv or "--diagnostic-case" in sys.argv:
        parser = argparse.ArgumentParser(description="C07 HeatTrim diagnostic traces")
        mode = parser.add_mutually_exclusive_group(required=True)
        mode.add_argument("--diagnostic", action="store_true")
        mode.add_argument("--diagnostic-case", choices=DIAGNOSTIC_WINDOWS)
        parser.add_argument("--output", type=Path, required=True)
        args = parser.parse_args()
        if args.diagnostic:
            diagnostic_batch(args.output.resolve())
        else:
            run_diagnostic_case(args.diagnostic_case, args.output.resolve())
        return
    root = Path(__file__).resolve().parent
    generated = len(sys.argv) > 1 and sys.argv[1] == "GENERATED_COLD"
    arm = "heat_trim"
    windows = ({"GENERATED_COLD": ("building_0501/fairbanks_3", "2023-03-28 05:00", 0, 144,
                                   ("unified", arm))}
               if generated else {"FAIRBANKS": (
                   "building_train_1/fairbanks_1", "2023-01-11 17:00", 0, 288, (arm,))})
    policies = {"unified": UnifiedDispatchPolicy, arm: HeatTrimPolicy}
    sources = tuple(root / file for file in (
        "hvac_heat_trim.py", "pilot_hvac_heat_trim.py", "hvac_unified_policy.py",
        "hvac_water_reset.py", "hvac_readback_fast.py",
        "hvac_dispatch_kernel.py", "hvac_response_kernel.py",
    ))
    if generated:
        gen.main(windows=windows, factories=policies, extra_sources=sources)
    else:
        pilot.main(windows=windows, extra_factories=policies, extra_sources=sources)


if __name__ == "__main__":
    main()
