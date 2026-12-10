"""Exercise the B02 integration without launching the numerical simulator."""

import atexit
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess

import pytest

from team_tools import run_batch as rb


ROSTER = (
    "building_train_1/fairbanks_1",
    "building_train_2/denver_8",
    "building_train_4/phoenix_8",
    "building_train_5/atlanta_6",
    "building_train_7/singapore_6",
)
BASELINE = "team3_heat_balance_r01"
CANDIDATE = "team3_flow_pressure_r04"
DIAG_ENV = "NMINDUI_PRESSURE_DIAGNOSTICS"
ASSETS = ("config.gin", "config.yaml", "floor_plan.npy", "zone_map.npy")


@pytest.fixture
def driver():
    from team_tools import run_nmindui_pressure

    return run_nmindui_pressure


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="utf-8")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def fixture_repo(tmp_path, monkeypatch, driver):
    manifest = Path(rb.DEFAULT_MANIFEST).read_text(encoding="utf-8")
    put(tmp_path / "configs/benchmark_manifest.yaml", manifest)
    put(tmp_path / "smart_buildings/training_set.yaml", json.dumps({
        "scenarios": [dict(zip(("building", "weather"), key.split("/"))) for key in ROSTER],
    }))
    put(tmp_path / ".gitignore", "/artifacts/\n")
    put(tmp_path / "smart_buildings/evaluate.py", "# official evaluator fixture\n")
    put(tmp_path / "score_leaderboard.py", "# official score fixture\n")
    put(tmp_path / "pyproject.toml", "# build metadata fixture\n")
    put(tmp_path / "uv.lock", "# locked dependency fixture\n")
    put(tmp_path / "team/evaluate_nmindui.py", "# wrapper fixture\n")
    put(tmp_path / "team/research/nmindui_20261209/pressure_trim.py", "# candidate fixture\n")
    for name in ("run_nmindui_pressure", "benchmark", "dataset", "run_batch",
                 "assemble_benchmark", "score_generated"):
        put(tmp_path / f"team_tools/{name}.py", f"# {name} fixture\n")
    for key in ROSTER:
        scenario = f"smart_buildings/training_scenarios/{key}"
        for name in ASSETS[1:]:
            put(tmp_path / scenario / name, f"{key} {name}\n")
        put(tmp_path / scenario / "config.gin", "\n".join([
            'weather_csv_path = "weather.csv"',
            f'floor_plan_filepath = "{scenario}/floor_plan.npy"',
            f'zone_map_filepath = "{scenario}/zone_map.npy"',
        ]))
    put(tmp_path / "weather.csv", "climate")
    for args in (("init", "-q"), ("add", "."), (
        "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
        "commit", "-qm", "fixture",
    )):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)
    monkeypatch.setattr(rb, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(rb, "DEFAULT_MANIFEST", tmp_path / "configs/benchmark_manifest.yaml")
    monkeypatch.setattr(rb, "DEFAULT_SCENARIOS", tmp_path / "smart_buildings/training_scenarios")
    return tmp_path


@pytest.fixture
def fake_child(monkeypatch):
    """Leave Git, the B02 runner, receipts, and assembler on their real paths."""
    real_run = subprocess.run
    options = {"calls": []}

    def dispatch(command, *args, **kwargs):
        if len(command) < 2 or command[1] != "-c" or "--policies" not in command:
            return real_run(command, *args, **kwargs)
        selected = {flag: command[command.index(flag) + 1] for flag in (
            "--policies", "--steps", "--results-dir", "--buildings", "--weathers",
        )}
        key = f"{selected['--buildings']}/{selected['--weathers']}"
        policy = selected["--policies"]
        steps = int(selected["--steps"])
        results = Path(selected["--results-dir"])
        options["calls"].append((key, policy, steps, results.parent.name, kwargs["timeout"]))
        assert "runpy.run_module('team.evaluate_nmindui', run_name='__main__')" in command[2]
        assert all(kwargs["env"][key] == "1" for key in rb.THREAD_LIMITS)
        diag_path = Path(kwargs["env"][DIAG_ENV])
        assert diag_path == results.parent / "diagnostics.json"

        failure = options.get("failure")
        if (key, policy) == options.get("fail_at"):
            if failure == "timeout":
                raise subprocess.TimeoutExpired(command, kwargs["timeout"])
            if failure == "exit":
                return subprocess.CompletedProcess(command, 7, "", "synthetic failure")

        Path(command[3]).write_text('{"process_cpu_s": 1.25}', encoding="utf-8")
        cost = 0.012 if policy == BASELINE else options.get("candidate_cost", 0.01)
        comfort = 0.02 if policy == BASELINE else options.get("candidate_comfort", 0.02)
        if policy == CANDIDATE and key == options.get("regression_at"):
            cost = 0.012001
        # Official components use signed regret and a weighted average.
        summary = {
            "policy": policy, "total_steps": steps,
            "total_reward": -(comfort + (2 / 4) * cost + 0.01) * steps,
            "productivity_weight": 1, "energy_weight": 2, "carbon_weight": 1,
            "total_normalized_productivity_regret": -4 * comfort * steps,
            "total_normalized_energy_cost": cost * steps,
            "total_normalized_carbon_emission": 0.04 * steps,
        }
        summary_dir = results / key / policy
        if (key, policy) == options.get("fail_at"):
            if failure == "horizon":
                summary["total_steps"] = 288
            if failure == "nan":
                summary["total_reward"] = float("nan")
            if failure == "components":
                summary["total_normalized_carbon_emission"] += 0.1
            if failure == "duplicate":
                put(results / key.upper() / policy / "extra" / "summary.json", "{}")
        put(summary_dir / "summary.json", json.dumps(summary))
        if options.get("measured"):
            put(summary_dir / "reward_components.csv",
                "electricity_energy_cost,natural_gas_energy_cost,carbon_emitted\n"
                + "1,2,3\n" * steps)

        counters = {"occupancy_guarded_steps": 0, "occupancy_ahu_on_steps": 4}
        if policy == CANDIDATE:
            trimmed = options.get("trimmed", 2)
            counters.update(on_plans=4, eligible_plans=3, trimmed_plans=trimmed,
                            modeled_fan_Wh_before=9.0, modeled_fan_Wh_after=9.0-trimmed,
                            max_flow_relative_error=1e-16 if trimmed else 0.0)
        diagnostic = {"schema_version": 1, "helper": "team.evaluate_nmindui", "instances": [
            {"policy": policy, "action_steps": steps, "counters": counters},
        ]}
        if (key, policy) == options.get("fail_at"):
            if failure in ("guarded", "guarded_mid_dispatch"):
                counters["occupancy_guarded_steps"] = 1
            if failure == "guarded_mid_dispatch":
                counters["on_plans"] += 1
            if failure == "diagnostic_policy":
                diagnostic["instances"][0]["policy"] = CANDIDATE
            if failure == "diagnostic_helper":
                diagnostic["helper"] = "team.evaluate_a"
            if failure == "missing_diagnostic":
                return subprocess.CompletedProcess(command, 0, "", "")
        put(diag_path, json.dumps(diagnostic))
        summary["diagnostic_sha256"] = hashlib.sha256(diag_path.read_bytes()).hexdigest()
        put(summary_dir / "summary.json", json.dumps(summary))
        if change := options.get("after_launch"):
            change()
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", dispatch)
    return options


def run(driver, repo, *args):
    code = driver.main(["--experiment-prefix", "pressure-test", *args])
    return code, repo / "artifacts/nmindui-pressure/pressure-test"


@pytest.mark.parametrize("name", [BASELINE, CANDIDATE])
def test_evaluator_wrapper_binds_exit_diagnostics_to_the_summary(tmp_path, monkeypatch, name):
    from smart_buildings import evaluate
    from team.research.nmindui_20261209.policy import Team3HeatBalancePolicy
    from team.research.nmindui_20261209.pressure_trim import Team3FlowPreservingPressurePolicy

    real_parents = {BASELINE: Team3HeatBalancePolicy, CANDIDATE: Team3FlowPreservingPressurePolicy}
    original_map = evaluate.POLICY_MAP.copy()
    hooks = []
    diag = tmp_path / "diagnostics.json"
    summary_path = tmp_path / "results" / ROSTER[0] / name / "summary.json"
    original_summary = {"policy": name, "total_steps": 288, "total_reward": -3.5}
    monkeypatch.setenv(DIAG_ENV, str(diag))
    monkeypatch.setattr(atexit, "register", lambda callback, *args: hooks.append((callback, args)))
    monkeypatch.setattr(Team3HeatBalancePolicy, "__init__", lambda self, *args: setattr(self, "k", 288))
    monkeypatch.setattr(Team3HeatBalancePolicy, "experiment_diagnostics",
                        lambda self: {"occupancy_ahu_on_steps": 0})
    monkeypatch.setattr(Team3FlowPreservingPressurePolicy, "experiment_diagnostics",
                        lambda self: {"occupancy_ahu_on_steps": 0})

    def fake_main():
        parent = real_parents[name]
        instrumented = evaluate.POLICY_MAP[name]
        assert issubclass(instrumented, parent)
        assert instrumented.get_action is parent.get_action
        assert instrumented._dispatch is parent._dispatch
        assert instrumented.reset is parent.reset
        assert instrumented({}, None).name == name
        put(summary_path, json.dumps(original_summary))
        assert not diag.exists()

    monkeypatch.setattr(evaluate, "main", fake_main)
    namespace = runpy.run_module("team.evaluate_nmindui", run_name="__main__")
    assert set(namespace["POLICY_MAP"]) == {BASELINE, CANDIDATE}
    assert evaluate.POLICY_MAP == original_map
    assert len(hooks) == 1
    callback, args = hooks[0]
    callback(*args)
    assert load(diag) == {"schema_version": 1, "helper": "team.evaluate_nmindui", "instances": [
        {"policy": name, "action_steps": 288,
         "counters": {"occupancy_ahu_on_steps": 0, "occupancy_guarded_steps": 0}},
    ]}
    assert load(summary_path) == {
        **original_summary, "diagnostic_sha256": hashlib.sha256(diag.read_bytes()).hexdigest(),
    }


@pytest.mark.parametrize("args", [
    ["--steps", "100"], ["--timeout-seconds", "0"], ["--timeout-seconds", "1801"],
    ["--max-wall-seconds", "-1"], ["--max-wall-seconds", "14401"],
    ["--policy", "pid"], ["--suite", "frozen_holdout"],
])
def test_rejects_invalid_cli_args(driver, args):
    with pytest.raises(SystemExit) as error:
        driver.main(["--experiment-prefix", "valid", *args])
    assert error.value.code == 2


@pytest.mark.parametrize("prefix", ["../oops", "a" * 49, "NUL", "trailing.", "already exists"])
def test_rejects_unsafe_prefix(driver, fixture_repo, prefix):
    assert driver.main(["--steps", "288", "--experiment-prefix", prefix]) == 2
    assert not (fixture_repo / "artifacts").exists()


def test_rejects_outside_scenario(driver, fixture_repo):
    code, output = run(driver, fixture_repo, "--scenario", "building_train_3/denver_8")
    assert code == 2
    assert not output.exists()


def test_refuses_existing_output(driver, fixture_repo, monkeypatch):
    output = fixture_repo / "artifacts/nmindui-pressure/pressure-test"
    put(output / "driver.json", "prior run")
    monkeypatch.setattr(rb, "run_batch", lambda args: pytest.fail("launched on existing output"))
    code, _ = run(driver, fixture_repo, "--steps", "288")
    assert code == 2
    assert (output / "driver.json").read_text() == "prior run"


def test_smoke_roster_and_global_cleanup(driver, fixture_repo, fake_child, monkeypatch):
    bootstrap, pin, registry = rb.EVALUATOR_BOOTSTRAP, rb.numeric_source_pin, rb.REGISTRY_PATH
    original_subprocess = rb.subprocess
    monkeypatch.setenv(DIAG_ENV, "ambient-value")
    code, output = run(driver, fixture_repo, "--steps", "288")
    assert code == 0
    assert [call[:4] for call in fake_child["calls"]] == [
        (key, policy, 288, f"pressure-test-{3 + 2 * row - column:03}")
        for row, key in enumerate(ROSTER[:3])
        for column, policy in ((2, BASELINE), (1, CANDIDATE))
    ]
    assert rb.EVALUATOR_BOOTSTRAP == bootstrap
    assert rb.numeric_source_pin is pin
    assert rb.REGISTRY_PATH == registry
    assert rb.subprocess is original_subprocess
    assert os.environ[DIAG_ENV] == "ambient-value"
    assert (output / "registry.csv").is_file()
    assert load(output / "report.json")["activation_observed"] is True
    assert load(output / "report.json")["mean_loss"] is None
    assert load(output / "assembled.json")["mean_loss"] is None


def test_full_matches_ten_arms_and_reports_weighted_paired_metrics(driver, fixture_repo, fake_child):
    fake_child["measured"] = True
    code, output = run(driver, fixture_repo, "--steps", "8640")
    assert code == 0
    assert [(key, policy) for key, policy, *_ in fake_child["calls"]] == [
        (key, policy) for key in ROSTER for policy in (BASELINE, CANDIDATE)
    ]
    report = load(output / "report.json")
    assert report["status"] == "ELIGIBLE_FOR_REVIEW"
    assert report["mean_loss"] == pytest.approx({BASELINE: 0.036, CANDIDATE: 0.035})
    assert report["relative_mean_loss_reduction"] == pytest.approx(1 / 36)
    assert [row["scenario"] for row in report["rows"]] == list(ROSTER)
    first = report["rows"][0]["candidate"]
    assert first["total_reward"] == pytest.approx(-302.4)
    assert first["weighted_comfort_loss"] == pytest.approx(0.02)
    assert first["weighted_cost_loss"] == pytest.approx(0.005)
    assert first["weighted_carbon_loss"] == pytest.approx(0.01)
    assert first["modeled_fan_Wh_saved"] == 2.0
    assert first["measured"]["total_energy_cost"] == 25920
    assert first["measured"]["total_carbon_emitted"] == 25920
    assembled = load(output / "assembled.json")
    assert len(assembled["rows"]) == 10
    assert {row["summary_binding"] for row in assembled["rows"]} == {"producer_bound"}
    index = load(output / "index.json")
    assert len(index["run_dirs"]) == 10
    receipt = load(output / "pressure-test-001/run.json")
    assert receipt["simulator_sha"] == assembled["source_sha"]
    assert all(name in receipt["numeric_sources_sha256"] for name in (
        "team/evaluate_nmindui.py", "team_tools/run_nmindui_pressure.py", "uv.lock",
        "team/research/nmindui_20261209/pressure_trim.py",
    ))


@pytest.mark.parametrize("options,gate", [
    ({"candidate_cost": 0.01199}, "relative_mean_loss_reduction"),
    ({"candidate_comfort": 0.020002}, "per_case_comfort_regression"),
    ({"regression_at": ROSTER[0]}, "per_case_total_loss_regression"),
    ({"trimmed": 0}, "activation"),
])
def test_full_gate_regressions_keep_r01(driver, fixture_repo, fake_child, options, gate):
    fake_child.update(options)
    code, output = run(driver, fixture_repo, "--steps", "8640")
    assert code == 0
    report = load(output / "report.json")
    assert report["status"] == "KEEP_R01"
    assert report["gates"][gate] is False
    assert report["mean_loss"] is not None


def test_single_full_pair_has_no_mean(driver, fixture_repo, fake_child):
    code, output = run(driver, fixture_repo, "--steps", "8640", "--scenario", ROSTER[0])
    assert code == 0
    assert len(fake_child["calls"]) == 2
    report = load(output / "report.json")
    assert report["status"] == "INCONCLUSIVE"
    assert report["mean_loss"] is None
    assert len(report["rows"]) == 1


@pytest.mark.parametrize("failure,status", [
    ("exit", "FAILED"), ("timeout", "TIMED_OUT"), ("missing_diagnostic", "FAILED_VALIDATION"),
    ("diagnostic_policy", "FAILED_VALIDATION"), ("diagnostic_helper", "FAILED_VALIDATION"),
    ("guarded", "FAILED_GUARD"), ("horizon", "FAILED_VALIDATION"),
    ("nan", "FAILED_VALIDATION"), ("components", "FAILED_VALIDATION"),
    ("duplicate", "FAILED_VALIDATION"),
])
def test_stops_without_retry_or_mean_after_failed_arm(driver, fixture_repo, fake_child, failure, status):
    fake_child.update(fail_at=(ROSTER[1], BASELINE), failure=failure)
    code, output = run(driver, fixture_repo, "--steps", "8640")
    assert code != 0
    assert len(fake_child["calls"]) == 3
    assert load(output / "driver.json")["status"] == status
    assert (output / "pressure-test-003/run.json").is_file()
    report = load(output / "report.json")
    assert report["mean_loss"] is None
    if failure == "guarded":
        assert report["status"] == "KEEP_R01"
        assert report["observed_guard"]["guarded_steps"] == 1
        assert report["observed_guard"]["experiment_id"] == "pressure-test-003"
    else:
        assert report["status"] == "INCONCLUSIVE"


def test_budget_is_enforced_between_arms(driver, fixture_repo, fake_child, monkeypatch):
    fake_time = [0.0]
    monkeypatch.setattr(driver, "_clock", lambda: fake_time[0])

    def debit():
        fake_time[0] += 4

    fake_child["after_launch"] = debit
    code, output = run(driver, fixture_repo, "--steps", "8640", "--max-wall-seconds", "7")
    assert code != 0
    assert [call[-1] for call in fake_child["calls"]] == [7, 3]
    assert load(output / "driver.json")["status"] == "INCOMPLETE_BUDGET"
    assert load(output / "report.json")["mean_loss"] is None


@pytest.mark.parametrize("changed", [
    "team/research/nmindui_20261209/pressure_trim.py", "team/evaluate_nmindui.py",
    "team_tools/run_nmindui_pressure.py", "uv.lock", "weather.csv",
    "configs/benchmark_manifest.yaml",
])
def test_stops_on_source_input_or_manifest_drift(driver, fixture_repo, fake_child, changed):
    fake_child["after_launch"] = lambda: put(fixture_repo / changed, "changed")
    code, output = run(driver, fixture_repo, "--steps", "8640")
    assert code != 0
    assert len(fake_child["calls"]) == 1
    assert load(output / "report.json")["mean_loss"] is None


def test_full_refuses_dirty_numerical_source(driver, fixture_repo, fake_child):
    put(fixture_repo / "team/research/nmindui_20261209/new_helper.py", "# extra untracked code")
    code, _ = run(driver, fixture_repo, "--steps", "8640")
    assert code == 2
    assert fake_child["calls"] == []


def test_rejects_manifest_roster_change_before_launch(driver, fixture_repo, fake_child):
    manifest = fixture_repo / "configs/benchmark_manifest.yaml"
    put(manifest, manifest.read_text().replace("weather: denver_8", "weather: denver_9", 1))
    code, _ = run(driver, fixture_repo, "--steps", "288")
    assert code == 2
    assert fake_child["calls"] == []


@pytest.mark.parametrize("change", ["source_pin", "bootstrap", "source_sha", "missing_summary", "duplicate"])
def test_rejects_invalid_receipts(driver, fixture_repo, fake_child, monkeypatch, change):
    real_batch = rb.run_batch

    def tamper(args):
        result = real_batch(args)
        directory = args.output_root / args.experiment_id
        path = directory / "run.json"
        receipt = load(path)
        if change == "source_pin":
            receipt["numeric_sources_sha256"]["uv.lock"] = "0" * 64
        elif change == "bootstrap":
            receipt["evaluator_bootstrap"] = receipt["evaluator_bootstrap"].replace(
                "team.evaluate_nmindui", "team.evaluate_a")
        elif change == "source_sha":
            receipt["commit_sha"] = "0" * 40
        elif change == "missing_summary":
            Path(receipt["scenario_runs"][0]["summary_path"]).unlink()
        else:
            receipt["scenario_runs"].append(receipt["scenario_runs"][0])
        put(path, json.dumps(receipt))
        return result

    monkeypatch.setattr(rb, "run_batch", tamper)
    code, output = run(driver, fixture_repo, "--steps", "8640")
    assert code != 0
    assert load(output / "driver.json")["status"] == "FAILED_VALIDATION"
    assert load(output / "report.json")["mean_loss"] is None


def test_no_smoke_activation_reports_insufficient_opportunity(driver, fixture_repo, fake_child):
    fake_child["trimmed"] = 0
    code, output = run(driver, fixture_repo, "--steps", "288")
    assert code == 0
    report = load(output / "report.json")
    assert report["status"] == "INSUFFICIENT_OPPORTUNITY"
    assert report["activation_observed"] is False
    assert report["mean_loss"] is None


def test_rechecks_previous_diagnostic_binding_before_full_assembly(driver, fixture_repo, fake_child):
    def tamper():
        if len(fake_child["calls"]) == 10:
            older = fixture_repo / "artifacts/nmindui-pressure/pressure-test/pressure-test-002/diagnostics.json"
            value = load(older)
            value["instances"][0]["counters"]["trimmed_plans"] = 1
            put(older, json.dumps(value))

    fake_child["after_launch"] = tamper
    code, output = run(driver, fixture_repo, "--steps", "8640")
    assert code != 0
    assert len(fake_child["calls"]) == 10
    assert load(output / "driver.json")["status"] == "FAILED_VALIDATION"
    assert load(output / "report.json")["mean_loss"] is None


def test_full_allows_dirty_research_documentation(driver, fixture_repo, fake_child):
    put(fixture_repo / "team/research/nmindui_20261209/notes.md", "edited working notes")
    code, _ = run(driver, fixture_repo, "--steps", "8640", "--scenario", ROSTER[0])
    assert code == 0
    assert len(fake_child["calls"]) == 2


def test_checks_measured_artifact_binding_after_assembly(driver, fixture_repo, fake_child, monkeypatch):
    fake_child["measured"] = True
    real_assemble = driver.assemble

    def tamper(*args):
        result = real_assemble(*args)
        csv_path = next(args[0][0].rglob("reward_components.csv"))
        put(csv_path, csv_path.read_text(encoding="utf-8").replace("1,2,3", "9,2,3", 1))
        return result

    monkeypatch.setattr(driver, "assemble", tamper)
    code, output = run(driver, fixture_repo, "--steps", "8640")
    assert code != 0
    assert load(output / "report.json")["mean_loss"] is None


def test_rejects_diagnostic_replacement_before_first_driver_observation(
    driver, fixture_repo, fake_child, monkeypatch,
):
    real_batch = rb.run_batch

    def tamper(args):
        result = real_batch(args)
        path = args.output_root / args.experiment_id / "diagnostics.json"
        diagnostic = load(path)
        diagnostic["instances"][0]["counters"]["occupancy_ahu_on_steps"] = 5
        put(path, json.dumps(diagnostic))
        return result

    monkeypatch.setattr(rb, "run_batch", tamper)
    code, output = run(driver, fixture_repo, "--steps", "8640")
    assert code != 0
    assert len(fake_child["calls"]) == 1
    report = load(output / "report.json")
    assert report["status"] == "INCONCLUSIVE"
    assert report["mean_loss"] is None
    assert "diagnostic" in report["failure"]


@pytest.mark.parametrize("setup_seconds, expected_timeout, stage_status", [
    (4, 3, "TIMED_OUT"),
    (8, None, "INCOMPLETE_BUDGET"),
])
def test_absolute_deadline_after_b02_setup(
    driver, fixture_repo, fake_child, monkeypatch, setup_seconds, expected_timeout, stage_status,
):
    now = [0.0]
    monkeypatch.setattr(driver, "_clock", lambda: now[0])
    real_setup = rb.current_worktree_fingerprint

    def slow_setup():
        now[0] += setup_seconds
        return real_setup()

    monkeypatch.setattr(rb, "current_worktree_fingerprint", slow_setup)
    fake_child.update(fail_at=(ROSTER[0], BASELINE), failure="timeout")
    code, output = run(driver, fixture_repo, "--steps", "8640", "--max-wall-seconds", "7")
    assert code != 0
    assert [call[-1] for call in fake_child["calls"]] == (
        [] if expected_timeout is None else [expected_timeout]
    )
    assert load(output / "driver.json")["status"] == stage_status
    receipt = load(output / "pressure-test-001/run.json")
    if expected_timeout is None:
        assert "wall budget exhausted before evaluator launch" in receipt["failure"]
    else:
        assert receipt["scenario_runs"][0]["timeout_seconds"] == expected_timeout
    assert load(output / "report.json")["mean_loss"] is None



def test_keeps_r01_when_guard_interrupts_candidate_diagnostic_updates(
    driver, fixture_repo, fake_child,
):
    fake_child.update(fail_at=(ROSTER[0], CANDIDATE), failure="guarded_mid_dispatch")
    code, output = run(driver, fixture_repo, "--steps", "8640")
    assert code != 0
    assert len(fake_child["calls"]) == 2
    report = load(output / "report.json")
    assert report["status"] == "KEEP_R01"
    assert report["mean_loss"] is None
    assert report["observed_guard"]["policy"] == CANDIDATE
    assert report["observed_guard"]["guarded_steps"] == 1
