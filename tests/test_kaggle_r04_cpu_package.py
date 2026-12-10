"""Validate Kaggle packaging without running the evaluator or installing anything."""

import hashlib
import json
from pathlib import Path
import stat
import subprocess
import sys
from zipfile import ZipFile, ZipInfo

import pytest

from team_tools import build_kaggle_r04_cpu as package


ROSTER = (
    "building_train_1/fairbanks_1",
    "building_train_2/denver_8",
    "building_train_4/phoenix_8",
    "building_train_5/atlanta_6",
    "building_train_7/singapore_6",
)
R01 = "team3_heat_balance_r01"
R04 = "team3_flow_pressure_r04"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo).decode("utf-8")


@pytest.fixture(scope="module")
def delivery(tmp_path_factory):
    output = tmp_path_factory.mktemp("r04") / "delivery"
    package.build(output)
    return output


@pytest.fixture
def notebook(delivery):
    path = delivery / "kaggle-r04-cpu.ipynb"
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def helpers(notebook):
    namespace = {}
    helper_cell = next(cell for cell in notebook["cells"] if cell["id"] == "helpers")
    exec("".join(helper_cell["source"]), namespace)
    return namespace


def test_source_zip_is_the_frozen_git_archive(delivery):
    manifest = json.loads((delivery / "manifest.json").read_text(encoding="utf-8"))
    source = delivery / "r04-source.zip.bin"
    assert manifest["source_sha"] == git(package.ROOT, "rev-parse", "HEAD").strip()
    assert manifest["source_zip_sha256"] == digest(source)
    assert manifest["builder_sha256"] == digest(Path(package.__file__))
    assert manifest["notebook_sha256"] == digest(delivery / "kaggle-r04-cpu.ipynb")
    names = git(package.ROOT, "ls-tree", "-r", "--name-only", manifest["source_sha"]).splitlines()
    with ZipFile(source) as archive:
        assert archive.testzip() is None
        assert {name for name in archive.namelist() if not name.endswith("/")} == set(names)
        for name in (
            "LICENSE", "NOTICE", "team_tools/run_nmindui_pressure.py",
            "team/research/nmindui_20261209/nmindui_original.py",
            "team/research/nmindui_20261209/pressure_trim.py",
            "pyproject.toml", "uv.lock",
        ):
            expected = subprocess.check_output(
                ["git", "show", f"{manifest['source_sha']}:{name}"], cwd=package.ROOT
            )
            assert archive.read(name) == expected
        for case in ROSTER:
            folder = f"smart_buildings/training_scenarios/{case}"
            for name in ("config.gin", "config.yaml", "floor_plan.npy", "zone_map.npy"):
                assert archive.getinfo(f"{folder}/{name}").file_size > 0
    with pytest.raises(FileExistsError):
        package.build(delivery)
    assert digest(source) == manifest["source_zip_sha256"]


def test_notebook_is_fresh_cpu_research_and_every_cell_compiles(notebook):
    assert notebook["nbformat"] == 4 and notebook["nbformat_minor"] == 5
    assert notebook["metadata"]["kernelspec"]["name"] == "python3"
    metadata = notebook["metadata"]["kaggle"]
    assert metadata["accelerator"] == "none"
    assert metadata["isGpuEnabled"] is False
    assert metadata["isInternetEnabled"] is True
    assert metadata["dataSources"] == []
    ids = [cell["id"] for cell in notebook["cells"]]
    assert len(ids) == len(set(ids))
    assert ids == ["readme", "settings", "helpers", "run", "results"]
    for cell in notebook["cells"]:
        assert isinstance(cell["metadata"], dict)
        assert isinstance(cell["source"], list)
        source = "".join(cell["source"])
        for forbidden in ("KAGGLE_KEY", "KAGGLE_USERNAME", "inference_server", "D:\\", "C:\\Users"):
            assert forbidden not in source
        if cell["cell_type"] == "code":
            assert cell["outputs"] == [] and cell["execution_count"] is None
            compile(source, cell["id"], "exec")
    assert "NOT RUN" in "".join(notebook["cells"][0]["source"])


def test_dirty_numerical_source_is_rejected(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    source = repo / "smart_buildings" / "evaluate.py"
    source.parent.mkdir()
    source.write_text("# original", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-qm", "test")
    source.write_text("# dirty source", encoding="utf-8")
    with pytest.raises(ValueError, match="clean"):
        package.require_clean_source(repo)


def test_discovers_one_exact_file_and_verifies_before_creating_snapshot(helpers, delivery, tmp_path):
    base = tmp_path / "input"
    dataset = base / "datasets" / "owner" / "private-r04"
    dataset.mkdir(parents=True)
    copied = dataset / "r04-source.zip.bin"
    copied.write_bytes((delivery / copied.name).read_bytes())
    manifest = json.loads((delivery / "manifest.json").read_text(encoding="utf-8"))
    repo = tmp_path / "snapshot"
    snapshot = helpers["prepare_source"](base, repo, manifest)
    assert snapshot != manifest["source_sha"]
    assert git(repo, "rev-parse", "HEAD").strip() == snapshot
    assert git(repo, "status", "--porcelain") == ""
    assert git(repo, "rev-parse", "HEAD^{tree}") == git(package.ROOT, "rev-parse", "HEAD^{tree}")
    assert manifest["source_sha"] in git(repo, "log", "-1", "--format=%s")
    assert digest(repo / "team/research/nmindui_20261209/nmindui_original.py") == (
        "43c20dde6ed3a8d9c8afa4736e16a4dbc4e7ec39b43496e60ff9ef0189b33f0b"
    )
    probe = subprocess.check_output(
        [
            sys.executable, "-B", "-c",
            "import json; from team_tools.run_nmindui_pressure import FrozenInputs; "
            "f = FrozenInputs.capture(True); "
            "print(json.dumps([f.sha, len(f.pairs), len(f.input_pins)]))",
        ],
        cwd=repo, env=helpers["child_env"](), encoding="utf-8",
    )
    assert json.loads(probe) == [snapshot, 5, 5]
    duplicate = base / copied.name
    duplicate.touch()
    with pytest.raises(ValueError, match="exactly one"):
        helpers["discover_source"](base, copied.name)
    duplicate.unlink()
    copied.write_bytes(b"tampered")
    rejected = tmp_path / "rejected"
    with pytest.raises(ValueError, match="SHA-256"):
        helpers["prepare_source"](base, rejected, manifest)
    assert not rejected.exists()


@pytest.mark.parametrize("name", ["../escape", "/absolute", "C:/drive", "a\\b", "folder/link"])
def test_extract_rejects_unsafe_paths_and_symlinks(helpers, tmp_path, name):
    archive_path = tmp_path / "source"
    with ZipFile(archive_path, "x") as archive:
        member = ZipInfo("a/b" if name == "a\\b" else name)
        if name == "folder/link":
            member.create_system = 3
            member.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(member, "outside")
    if name == "a\\b":
        archive_path.write_bytes(archive_path.read_bytes().replace(b"a/b", b"a\\b"))
    target = tmp_path / "snapshot"
    with pytest.raises(ValueError, match="Unsafe"):
        helpers["extract_source"](archive_path, target)
    assert not target.exists()


@pytest.mark.parametrize(("kernel_minor", "system_python"), [
    (12, None),
    (13, "/usr/bin/python3.12"),
    (13, None),
])
def test_setup_without_ensurepip_uses_declared_pins_and_child_runtime_check(
    helpers, tmp_path, monkeypatch, delivery, kernel_minor, system_python
):
    calls = []
    uv_environments = []
    commands = {"uv": "/usr/bin/uv", "python3.12": system_python}
    monkeypatch.setattr(helpers["shutil"], "which", commands.get)

    def fake_run(command, **kwargs):
        calls.append(command)
        if command[1:3] == ["-m", "venv"]:
            raise subprocess.CalledProcessError(1, command, stderr="ensurepip is not available")
        output = ""
        if "sys.version_info" in command[-1]:
            output = json.dumps([3, kernel_minor])
        if command[0] == "/usr/bin/uv":
            uv_environments.append(kwargs["env"])
            if "find" in command:
                output = "/working/r04-python/cpython-3.12/bin/python3.12"
        if len(command) > 2 and "import numpy" in command[2]:
            output = json.dumps({
                "python": "3.12.12", "numpy": "2.0.2", "numba": "0.60.0",
                "accelerator": "cpu", "threads": 1,
            })
        return subprocess.CompletedProcess(command, 0, stdout=output)

    monkeypatch.setattr(helpers["subprocess"], "run", fake_run)
    manifest = json.loads((delivery / "manifest.json").read_text(encoding="utf-8"))
    repo = tmp_path / "snapshot"
    helpers["extract_source"](delivery / manifest["source_zip"], repo)
    managed = tmp_path / "r04-python"
    engine, runtime = helpers["setup_environment"](
        repo, tmp_path / "env", helpers["child_env"](), managed
    )
    assert all(call[1:3] != ["-m", "venv"] for call in calls)
    assert all(env["UV_PYTHON_INSTALL_DIR"] == str(managed) for env in uv_environments)
    uv_install = ["/usr/bin/uv", "--no-config", "python", "install", "3.12", "--no-bin"]
    if kernel_minor == 13 and system_python is None:
        assert uv_install in calls
        selected_python = "/working/r04-python/cpython-3.12/bin/python3.12"
    else:
        assert uv_install not in calls
        selected_python = system_python or sys.executable
    assert [
        "/usr/bin/uv", "--no-config", "venv", "--python", selected_python,
        "--seed", str(tmp_path / "env"),
    ] in calls
    install = next(call for call in calls if call[1:3] == ["-m", "pip"])
    assert str(engine) == install[0]
    assert {"numpy==2.0.2", "numba==0.60.0", "opencv-python==4.13.0.92"}.issubset(install)
    assert runtime["numpy"] == "2.0.2"
    assert runtime["numba"] == "0.60.0"
    assert helpers["child_env"]()["CUDA_VISIBLE_DEVICES"] == ""
    assert helpers["child_env"]()["OMP_NUM_THREADS"] == "1"


@pytest.fixture
def stub_driver(tmp_path, monkeypatch, helpers):
    def prepare(input_root, repo, manifest):
        module = repo / "team_tools" / "run_nmindui_pressure.py"
        module.parent.mkdir(parents=True)
        module.write_text(
            """
import json
import os
from pathlib import Path
import sys

args = dict(zip(sys.argv[1::2], sys.argv[2::2]))
prefix = args["--experiment-prefix"]
steps = int(args["--steps"])
assert args["--timeout-seconds"] == "1800" and args["--max-wall-seconds"] == "14400"
assert os.environ["NUMBA_NUM_THREADS"] == "1"
cases = """ + repr(ROSTER) + """
policies = """ + repr((R01, R04)) + """
expected = [
    {"id": f"{prefix}-{index:03}", "scenario": scenario, "policy": policy}
    for index, (scenario, policy) in enumerate(
        ((scenario, policy) for scenario in cases for policy in policies), start=1
    )
]
stage = Path("artifacts/nmindui-pressure") / prefix
stage.mkdir(parents=True)
(stage / "raw-arm.txt").write_text("raw stub evidence", encoding="utf-8")
print("driver stdout")
print("driver stderr", file=sys.stderr)
full = prefix in {"full", "incomplete"} and steps == 8640
smoke = steps == 288
status = "SUCCEEDED_FULL" if full else ("SUCCEEDED_SMOKE" if smoke else "FAILED_TIMEOUT")
attempts = [{**job, "status": "VERIFIED"} for job in expected[:(8 if prefix == "incomplete" else 10 if full else 2)]]
rows = [
    {
        "scenario": case, "baseline": {"loss": 1.0}, "candidate": {"loss": 0.9},
        "delta_loss": -0.1,
    }
    for case in cases[:(5 if full else 1)]
]
payloads = {
    "driver.json": {
        "status": status, "failure": None if full or smoke else "stub timeout",
        "steps": steps, "source_sha": "a" * 40, "jobs_expected": expected,
        "runtime_wall_s": 12.5, "workers": 1, "retries": 0,
    },
    "index.json": {"attempts": attempts},
    "report.json": {
        "driver_status": status, "steps": steps, "source_sha": "a" * 40, "rows": rows,
        "status": "ELIGIBLE_FOR_REVIEW", "mean_loss": {policies[0]: 1.0, policies[1]: 0.9},
        "relative_mean_loss_reduction": 0.1, "gates": {"activation": True},
    },
}
for name, result in payloads.items():
    (stage / name).write_text(json.dumps(result), encoding="utf-8")
sys.exit(0 if full or smoke else 1)
""",
            encoding="utf-8",
        )
        return "a" * 40

    monkeypatch.setitem(helpers, "prepare_source", prepare)
    monkeypatch.setitem(helpers, "setup_environment", lambda *_: (Path(sys.executable), {"threads": 1}))
    return tmp_path / "working"


def test_completed_stub_exports_summary_and_all_raw_files(helpers, stub_driver):
    output = helpers["run_experiment"](stub_driver, stub_driver, "full", "full", {"source_sha": "b" * 40})
    summary = json.loads((output / "r04-summary.json").read_text(encoding="utf-8"))
    assert summary["status"] == "VERIFIED_FULL"
    assert summary["mean_loss"] == {R01: 1.0, R04: 0.9}
    assert summary["verified_arms"] == 10
    assert summary["source"]["source_sha"] == "b" * 40
    assert summary["snapshot_sha"] == "a" * 40
    with ZipFile(output / "r04-results.zip") as result:
        assert {
            "r04-summary.json", "source-manifest.json", "driver.stdout.log", "driver.stderr.log",
            "raw/driver.json", "raw/index.json", "raw/report.json", "raw/raw-arm.txt",
        }.issubset(result.namelist())
        assert b"driver stdout" in result.read("driver.stdout.log")
        assert b"driver stderr" in result.read("driver.stderr.log")
    with pytest.raises(FileExistsError):
        helpers["run_experiment"](stub_driver, stub_driver, "full", "full", {})


def test_timeout_exports_partial_but_suppresses_unverified_means(helpers, stub_driver):
    with pytest.raises(subprocess.CalledProcessError):
        helpers["run_experiment"](stub_driver, stub_driver, "full", "timeout", {"source_sha": "b" * 40})
    output = stub_driver / "timeout"
    summary = json.loads((output / "r04-summary.json").read_text(encoding="utf-8"))
    assert summary["status"] == "FAILED_TIMEOUT"
    assert summary["verified_arms"] == 2 and len(summary["cases"]) == 1
    assert summary["mean_loss"] is None and summary["gates"] is None
    with ZipFile(output / "r04-results.zip") as result:
        assert "raw/raw-arm.txt" in result.namelist()


def test_optional_preflight_cannot_publish_means(helpers, stub_driver):
    output = helpers["run_experiment"](stub_driver, stub_driver, "preflight", "smoke", {})
    summary = json.loads((output / "r04-summary.json").read_text(encoding="utf-8"))
    assert summary["status"] == "PREFLIGHT_ONLY"
    assert summary["steps"] == 288
    assert summary["mean_loss"] is None


def test_setup_failure_also_exports_evidence(helpers, tmp_path, monkeypatch):
    def fail(*_args):
        raise FileNotFoundError("source dataset absent")

    monkeypatch.setitem(helpers, "prepare_source", fail)
    with pytest.raises(FileNotFoundError, match="dataset absent"):
        helpers["run_experiment"](tmp_path, tmp_path, "full", "setup-fail", {})
    output = tmp_path / "setup-fail"
    summary = json.loads((output / "r04-summary.json").read_text(encoding="utf-8"))
    assert summary["status"] == "FAILED_SETUP"
    assert summary["mean_loss"] is None
    with ZipFile(output / "r04-results.zip") as result:
        assert "source-manifest.json" in result.namelist()



def test_missing_verified_arms_in_success_receipt_fail_closed(helpers, stub_driver):
    with pytest.raises(RuntimeError, match="ten verified"):
        helpers["run_experiment"](stub_driver, stub_driver, "full", "incomplete", {})
    output = stub_driver / "incomplete"
    summary = json.loads((output / "r04-summary.json").read_text(encoding="utf-8"))
    assert summary["status"] == "FAILED_VALIDATION"
    assert summary["verified_arms"] == 8
    assert summary["mean_loss"] is None
    assert (output / "r04-results.zip").is_file()

