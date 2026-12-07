"""Synthetic observation replay and fake runner tests; no simulator rollout."""

from copy import deepcopy
import io
import hashlib
import json
from pathlib import Path
import signal
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from team_tools import pilot_hvac_heat_trim as diagnostic
from team_tools.hvac_heat_trim import HeatTrimPolicy
from smart_buildings.smart_control.utils.rl_types import bounded_spec


@pytest.fixture
def synthetic():
    names = ["hod_sin_000", "hod_cos_000", "dow_sin_000", "dow_cos_000",
             "comfort_mode_now", "comfort_mode_soon", "num_occupants",
             "ahs_ahu_1_outside_air_temperature_sensor",
             "ahs_ahu_1_supply_air_flowrate_sensor", "hws_supply_water_temperature_sensor"]
    values = [0., -1., 0., 1., 1., 0., 2., 280., 2., 335.]
    for i in (1, 2):
        names.extend(f"VAV_{i}_" + suffix for suffix in (
            "zone_air_temperature_sensor", "zone_air_heating_temperature_setpoint_sensor",
            "zone_air_cooling_temperature_setpoint_sensor", "supply_air_flowrate_setpoint"))
        values.extend([-.6, 294., 297., 2.])
    meta = dict(n_continuous_action=9, n_discrete_action=2,
                temp_indices=[0], pressure_indices=[1, 4], recirculation_indices=[2],
                water_indices=[3], ahu_zone_assignments={"ahu_1": ["room_1", "room_2"]},
                zone_action_indices={f"VAV_{i}": dict(
                    supply_air_damper_percentage_command=5 + (i - 1) * 2,
                    reheat_valve_percentage_command=6 + (i - 1) * 2) for i in (1, 2)},
                observation_field_names=names, comfort_temp_window=(294., 297.),
                eco_temp_window=(290., 300.), morning_start_hour=8, evening_start_hour=18,
                observation_normalization_metadata={
                    "zone_air_temperature_sensor": dict(sample_mean=295., sample_std=5.)},
                action_normalization_metadata={})
    spec = {key: bounded_spec(shape=(n,), dtype=np.dtype(dtype), minimum=lo, maximum=1)
            for key, n, dtype, lo in (("continuous_action", 9, "float32", -1),
                                     ("discrete_action", 2, "int32", 0))}
    return meta, spec, np.array(values, dtype=np.float32)


def state(value):
    if isinstance(value, np.ndarray):
        return (value.dtype.str, value.shape, value.tobytes())
    if isinstance(value, dict):
        return {k: state(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [state(v) for v in value]
    if callable(value):
        return (value.__module__, value.__qualname__)
    if hasattr(value, "__dict__"):
        return (type(value), state(vars(value)))
    return value


def test_trace_on_off_action_and_entire_policy_state_parity(synthetic, monkeypatch):
    meta, spec, initial = synthetic
    baseline, observed = (HeatTrimPolicy(deepcopy(meta), spec) for _ in range(2))
    metadata_before = state(meta)
    stream = io.StringIO()
    trace = diagnostic.HeatTrimTrace(observed, meta, stream)
    observations = []
    for outside in [305.] * 3 + [280.] * 4 + [230.] * 4 + [305.] * 4:
        obs = initial.copy()
        obs[7] = outside
        observations.append(obs)
    off_hours, fallback = initial.copy(), initial.copy()
    off_hours[4] = 0
    fallback[9] = 370.
    observations.extend([off_hours, fallback])
    calls = {"baseline": 0, "observed": 0}
    model_calls = {"baseline": {}, "observed": {}}
    for name, engine in (("baseline", baseline), ("observed", observed)):
        original = engine.get_action
        def counted(obs, key=name, action=original):
            calls[key] += 1
            return action(obs)
        monkeypatch.setattr(engine, "get_action", counted)
        for branch in ("normal", "cold"):
            for method in ("update", "remember", "projection" if branch == "normal" else "demand"):
                model = getattr(engine, branch).layouts[0][-1]
                key = branch + "." + method
                model_calls[name][key] = 0
                original_method = getattr(model, method)
                def counted_model(*args, group=name, field=key, fn=original_method, **kwargs):
                    model_calls[group][field] += 1
                    return fn(*args, **kwargs)
                monkeypatch.setattr(model, method, counted_model)
    # Exclude the two distinct test spies when comparing policy state.
    def engine_state(engine):
        return state({k: v for k, v in vars(engine).items() if k != "get_action"})
    for _ in range(2):
        baseline.reset()
        observed.reset()
        for obs in observations:
            obs.flags.writeable = False
            before = obs.tobytes()
            expected, actual = baseline.get_action(obs), trace.get_action(obs)
            assert state(expected) == state(actual)
            assert engine_state(baseline) == engine_state(observed)
            assert before == obs.tobytes()
    assert calls == dict(baseline=34, observed=34)
    assert model_calls["baseline"] == model_calls["observed"]
    assert all(n > 0 for n in model_calls["observed"].values())
    assert metadata_before == state(meta)
    rows = [json.loads(s) for s in stream.getvalue().splitlines()]
    assert {row["active_mode"] for row in rows} == {"warm", "heating", "extreme"}
    assert any(row["fallback"] for row in rows)
    assert any(any(row["trim_after_K"]) for row in rows)
    assert not any(rows[0]["trim_after_K"])
    assert observed.normal.prediction_samples > 0
    assert observed.cold.layouts[0][-1].accepted.sum() > 0
    assert any(row["interventions"]["mode_switches"] for row in rows)
    for row in rows:
        active = "cold" if row["active_mode"] == "extreme" else "normal"
        assert row["branch_diagnostics_after"][active]["active"]
        for plan in row["planner_calls"]:
            assert plan["branch"] == active
            assert "estimated_output" in plan
            if active == "cold":
                assert plan["inputs"]["projected_K"]["status"] == "unavailable"
        assert row["original_rooms"][0]["band_K"] == [294., 297.]
        assert row["original_rooms"][0]["room"] == "room_1"
    heating = next(row for row in rows if row["active_mode"] == "heating")
    assert heating["branch_rooms_after_trim"]["normal"][0]["band_K"][0] > 294.
    assert heating["original_rooms"][0]["band_gap_K"] == pytest.approx(2.)


@pytest.mark.parametrize("outside,branch", [(280., "normal"), (230., "cold")])
def test_successful_planner_hook_forwards_once_and_returns_original_plan(synthetic, outside, branch, monkeypatch):
    meta, spec, obs = synthetic
    engine = HeatTrimPolicy(meta, spec)
    obs[7] = outside
    target = engine.normal if branch == "normal" else diagnostic.adaptive
    original = target.plan_air_handler
    spy = Mock(wraps=original)
    monkeypatch.setattr(target, "plan_air_handler", spy)
    trace = diagnostic.HeatTrimTrace(engine, meta, io.StringIO())
    trace.get_action(obs)
    assert spy.call_count == len(trace.plans) == 1
    assert target.plan_air_handler is spy
    assert trace.plans[0]["branch"] == branch
    assert trace.plans[0]["estimated_output"]["pressure_pa"] >= 0


@pytest.mark.parametrize("outside,branch", [(280., "normal"), (230., "cold")])
def test_planner_forwards_once_and_restores_hooks_after_exception(synthetic, outside, branch, monkeypatch):
    meta, spec, obs = synthetic
    engine = HeatTrimPolicy(meta, spec)
    obs[7] = outside
    boom = Mock(side_effect=RuntimeError("planner failed"))
    target = engine.normal if branch == "normal" else diagnostic.adaptive
    attribute = "plan_air_handler"
    monkeypatch.setattr(target, attribute, boom)
    trace = diagnostic.HeatTrimTrace(engine, meta, io.StringIO())
    with pytest.raises(RuntimeError, match="planner failed"):
        trace.get_action(obs)
    assert boom.call_count == 1
    assert getattr(target, attribute) is boom
    assert "get_action" not in vars(engine.normal)
    assert "get_action" not in vars(engine.cold)
    if branch == "cold":
        assert trace.plans[0]["branch"] == "cold"


def test_trace_copies_planner_inputs_outputs_and_logs_transition_without_env_query(synthetic):
    meta, spec, obs = synthetic
    stream = io.StringIO()
    trace = diagnostic.HeatTrimTrace(HeatTrimPolicy(meta, spec), meta, stream, lambda: "before")
    action = trace.get_action(obs)
    tracker = SimpleNamespace(timestamps=["after"], reward_components=[{"normalized_energy_cost": 3.}],
                              zone_temps=[[292., 292.]], ahu_log=[{"ahu_flow_rates": [2.]}])
    trace.transition(action, obs, -4., tracker, "before")
    row, transition = [json.loads(s) for s in stream.getvalue().splitlines()]
    obs[:] = 0
    action["continuous_action"][:] = 0
    assert row["observation_before"][9] == 335.
    assert row["planner_calls"][0]["inputs"]["zone_K"] == [292., 292.]
    assert transition["timestamp_before"] == "before" and transition["timestamp_after"] == "after"
    assert transition["official_reward"] == -4.
    assert transition["tracker_posthoc"]["reward_components"] == {"normalized_energy_cost": 3.}
    assert transition["validated_action"]["continuous_action"] != [0.] * 9
    assert row["hws_commands"]["temperature"]["native"]["status"] == "unavailable"
    assert trace.step == 1


def test_native_hws_commands_use_supplied_normalizer(synthetic):
    meta, spec, obs = synthetic
    meta["action_normalization_metadata"]["supply_water_temperature_setpoint"] = dict(
        min_native_value=310., max_native_value=350., min_normalized_value=-1., max_normalized_value=1.)
    trace = diagnostic.HeatTrimTrace(HeatTrimPolicy(meta, spec), meta, io.StringIO())
    action = dict(continuous_action=np.zeros(9), discrete_action=np.ones(2))
    assert trace.hws_commands(action)["temperature"]["native"] == 330.


@pytest.mark.parametrize("returncode", [0, 7, "timeout", "interrupt"])
def test_batch_shared_deadline_threads_and_partial_receipt(tmp_path, monkeypatch, returncode):
    clock = iter([0., 10., 20., 100., 150., 160.])
    monkeypatch.setattr(diagnostic.time, "monotonic", lambda: next(clock))
    processes = []
    class Process:
        pid = 54321
        def __init__(self, command, **kwargs):
            self.command, self.options, self.waits = command, kwargs, []
            processes.append(self)
            folder = Path(command[-1])
            folder.mkdir()
            (folder / "trace.jsonl").write_text('{"event":"decision"}\n')
        def wait(self, timeout=None):
            self.waits.append(timeout)
            if timeout is not None and returncode == "timeout":
                raise subprocess.TimeoutExpired(self.command, timeout)
            if timeout is not None and returncode == "interrupt":
                raise KeyboardInterrupt()
            return 0 if isinstance(returncode, str) else returncode
    monkeypatch.setattr(diagnostic.subprocess, "Popen", Process)
    kill = Mock()
    monkeypatch.setattr(diagnostic.os, "killpg", kill)
    output = tmp_path / "new-run"
    if returncode:
        with pytest.raises((RuntimeError, subprocess.TimeoutExpired, KeyboardInterrupt)):
            diagnostic.diagnostic_batch(output)
    else:
        diagnostic.diagnostic_batch(output)
    receipt = json.loads((output / "batch.json").read_text())
    for process in processes:
        assert all(process.options["env"][name] == "1" for name in diagnostic.THREAD_VARIABLES)
        assert process.options["start_new_session"]
    assert processes[0].waits[0] == 580.
    if returncode == 0:
        assert processes[1].waits[0] == 450.
        assert receipt["status"] == "DIAGNOSTIC_ONLY"
    else:
        assert len(processes) == 1
        assert (output / "fairbanks/trace.jsonl").read_text() == '{"event":"decision"}\n'
        assert (output / "fairbanks/supervisor_failure.json").is_file()
        if returncode in ("timeout", "interrupt"):
            kill.assert_called_once_with(54321, signal.SIGKILL)
            assert processes[0].waits == [580., None]
    monkeypatch.setattr(diagnostic.time, "monotonic", lambda: 0.)
    with pytest.raises(FileExistsError):
        diagnostic.diagnostic_batch(output)


def test_diagnostic_windows_are_explicit_reset_windows():
    assert diagnostic.DIAGNOSTIC_WINDOWS == {
        "FAIRBANKS": ("building_train_1/fairbanks_1", "2023-01-11 17:00", 0, 288),
        "PHOENIX": ("building_train_4/phoenix_8", "2023-11-20 05:00", 0, 288),
    }


def test_real_supervisor_timeout_keeps_flushed_partial_trace(tmp_path, monkeypatch):
    real_popen = subprocess.Popen
    def launch_stub(command, **kwargs):
        worker = (
            "from pathlib import Path; import time, sys; p=Path(sys.argv[1]); p.mkdir(); "
            "(p/'trace.jsonl').write_text('partial\\n'); time.sleep(60)"
        )
        return real_popen([diagnostic.sys.executable, "-c", worker, command[-1]], **kwargs)
    monkeypatch.setattr(diagnostic.subprocess, "Popen", launch_stub)
    monkeypatch.setattr(diagnostic, "BUDGET_SECONDS", 1.)
    output = tmp_path / "timeout"
    with pytest.raises(subprocess.TimeoutExpired):
        diagnostic.diagnostic_batch(output)
    assert (output / "fairbanks/trace.jsonl").read_text() == "partial\n"
    receipt = json.loads((output / "batch.json").read_text())
    assert receipt["status"] == "TIMED_OUT"
    assert list(receipt["cases"]) == ["FAIRBANKS"]


@pytest.mark.parametrize("fail", [False, True])
def test_diagnostic_case_uses_existing_loop_with_observer_and_restores_globals(
        synthetic, tmp_path, monkeypatch, fail):
    meta, spec, obs = synthetic
    obs[9] = 370.  # Labelled synthetic fallback, avoiding any environment creation.
    scenarios = tmp_path / "scenarios"
    source = scenarios / "building_train_1/fairbanks_1"
    source.mkdir(parents=True)
    (source / "config.gin").write_text("start_timestamp = '2023-01-01 00:00'\n")
    monkeypatch.setattr(diagnostic.rb, "DEFAULT_SCENARIOS", scenarios)
    monkeypatch.setattr(diagnostic.rb, "numeric_source_pin", lambda: {})
    monkeypatch.setattr(diagnostic.rb, "scenario_input_pin", lambda *a: {})
    class FakeTracker:
        def __init__(self, env):
            self.env = env
            self.timestamps, self.reward_components, self.zone_temps, self.ahu_log = [], [], [], []
        def step(self, action):
            self.env.building.current_timestamp = "after"
            self.timestamps.append("after")
            self.reward_components.append({"normalized_productivity_regret": -1.})
            self.zone_temps.append([292., 292.])
            self.ahu_log.append({"ahu_run_cmds": [1]})
            return obs.copy(), -1., False, False, {}
    monkeypatch.setattr(diagnostic.isolation.evaluate, "SimulationTracker", FakeTracker)
    original_factory = diagnostic.isolation.TeamHVACResearchPolicy
    def fake_run(folder, config, scenario_dir, warmup, steps, arm):
        assert warmup == 0 and steps == 288 and arm == "heat_trim"
        assert "2023-01-11 17:00" in config.read_text()
        tracker = diagnostic.isolation.evaluate.SimulationTracker(
            SimpleNamespace(building=SimpleNamespace(current_timestamp="before")))
        observer = diagnostic.isolation.TeamHVACResearchPolicy(meta, spec)
        for _ in range(steps):
            action = diagnostic.isolation.evaluate.validate_action(observer.get_action(obs), spec)
            tracker.step(action)
            if fail:
                raise ValueError("synthetic runner failure")
        return {"steps": steps}, None
    monkeypatch.setattr(diagnostic.isolation, "run_arm", fake_run)
    folder = tmp_path / "case"
    if fail:
        with pytest.raises(ValueError, match="synthetic runner failure"):
            diagnostic.run_diagnostic_case("FAIRBANKS", folder)
        receipt = json.loads((folder / "failure.json").read_text())
        assert receipt["completed_steps"] == 1
        assert receipt["status"] == "FAILED_OR_INTERRUPTED"
        assert "synthetic runner failure" in receipt["error"]
        assert not (folder / "results.json").exists()
        records = [json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines()]
        assert len(records) == 2
        assert [row["event"] for row in records] == ["decision", "transition"]
    else:
        diagnostic.run_diagnostic_case("FAIRBANKS", folder)
        result = json.loads((folder / "results.json").read_text())
        assert result["row"]["fallback_steps"] == 288
        records = [json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines()]
        assert len(records) == 576 and records[-1]["step"] == 287
    metadata = json.loads((folder / "metadata.json").read_text())
    assert metadata["metadata"] == diagnostic.snapshot(meta)
    for name, box in spec.items():
        captured = metadata["action_spec"][name]
        assert captured["shape"] == list(box.shape)
        assert captured["dtype"] == str(box.dtype)
        np.testing.assert_array_equal(captured["minimum"], box.low)
        np.testing.assert_array_equal(captured["maximum"], box.high)
    assert diagnostic.isolation.evaluate.SimulationTracker is FakeTracker
    assert diagnostic.isolation.TeamHVACResearchPolicy is original_factory


def test_snapshot_marks_missing_and_nonfinite_values():
    assert diagnostic.snapshot(np.nan)["status"] == "unavailable"
    assert diagnostic.snapshot({"days": {1, 2}})["days"] == [1, 2]


@pytest.mark.parametrize("generated", [False, True])
def test_legacy_driver_modes_keep_their_entry_points(monkeypatch, generated):
    main = Mock()
    target = diagnostic.gen if generated else diagnostic.pilot
    monkeypatch.setattr(target, "main", main)
    monkeypatch.setattr(diagnostic.sys, "argv", ["driver", "GENERATED_COLD" if generated else "FAIRBANKS"])
    diagnostic.main()
    windows = main.call_args.kwargs["windows"]
    assert next(iter(windows.values()))[3] == (144 if generated else 288)


def test_algorithm_payloads_match_notebook_and_b_revision():
    repo = diagnostic.rb.REPO_ROOT
    notebook = json.loads((repo / "team/submission/Team3_HeatTrim_Research_20261202.ipynb").read_bytes())
    records = notebook["metadata"]["project_provenance"]["sources"]
    assert len(records) == len(diagnostic.SOURCES) == 14
    assert [row["path"] for row in records] == list(diagnostic.SOURCES)
    for row in records:
        current = (repo / row["path"]).read_bytes()
        pinned = subprocess.check_output(["git", "--no-optional-locks", "show", "027567b:" + row["path"]], cwd=repo)
        assert current == pinned
        assert hashlib.sha256(current).hexdigest() == row["lf_sha256"]
