"""Unit check receipt fixtures: never invoke a real pytest child in these tests."""

from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from team_tools import run_validation_checks as checks


@pytest.mark.parametrize("tag", ["testsuite", "testsuites"])
def test_junit_counts_carry_skip_and_subtest_counts_without_relabeling(tmp_path, tag):
    content = '<testsuite tests="8" failures="0" errors="0" skipped="1" />'
    if tag == "testsuites":
        content = '<testsuites>' + content + '</testsuites>'
    path = tmp_path / "report.xml"
    path.write_text(content, encoding="utf-8")
    assert checks.junit_counts(path) == {"tests": 8, "failures": 0, "errors": 0, "skipped": 1}


@pytest.mark.parametrize("content", [
    '<testsuites />', '<foo />', '<testsuite tests="-1" failures="0" errors="0" skipped="0" />',
    '<testsuite tests="1" failures="0" errors="0" skipped="2" />',
])
def test_malformed_junit_cannot_pass(tmp_path, content):
    path = tmp_path / "report.xml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        checks.junit_counts(path)


@pytest.fixture
def local_sources(tmp_path, monkeypatch):
    root = tmp_path / "source"
    root.mkdir()
    source = root / "module.py"
    source.write_bytes(b"x = 1\n")
    monkeypatch.setattr(checks, "SOURCE", ("module.py",))
    monkeypatch.setattr(checks, "CANDIDATE", ("module.py",))
    monkeypatch.setattr(checks, "git_info", lambda _: {"head": "a" * 40, "working_tree_dirty": False})
    return root, source


def fake_child(returncode=0, *, skip=0, mutate=None):
    def run(command, **kwargs):
        assert command[1:7] == ["-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"]
        assert kwargs["env"]["NUMBA_NUM_THREADS"] == "1"
        xml = Path(next(arg.partition("=")[2] for arg in command if arg.startswith("--junitxml=")))
        xml.write_text(f'<testsuite tests="3" failures="0" errors="0" skipped="{skip}" />', encoding="utf-8")
        if mutate:
            mutate()
        return SimpleNamespace(returncode=returncode)
    return run


def test_success_has_source_and_output_bindings(local_sources, tmp_path, monkeypatch):
    root, _ = local_sources
    monkeypatch.setattr(checks.subprocess, "run", fake_child(skip=1))
    receipt = checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)
    assert receipt["status"] == "PASSED"
    assert receipt["junit_counters"]["skipped"] == 1
    assert receipt["source_before"] == receipt["source_after"]
    assert set(receipt["artifact_sha256"]) == {"stdout.log", "stderr.log", "junit.xml"}
    assert receipt["process_cpu_seconds"] is None
    with pytest.raises(FileExistsError):
        checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)


def test_source_mutation_invalidates_green_test(local_sources, tmp_path, monkeypatch):
    root, source = local_sources
    monkeypatch.setattr(checks.subprocess, "run", fake_child(mutate=lambda: source.write_text("x=2\n")))
    result = checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)
    assert result["status"] == "SOURCE_DRIFT"


@pytest.mark.parametrize("returncode,expected", [(1, "FAILED"), (5, "INCOMPLETE")])
def test_exit_code_cannot_be_hidden_by_xml(local_sources, tmp_path, monkeypatch, returncode, expected):
    root, _ = local_sources
    monkeypatch.setattr(checks.subprocess, "run", fake_child(returncode))
    assert checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)["status"] == expected


def test_timeout_preserves_failure_receipt(local_sources, tmp_path, monkeypatch):
    root, _ = local_sources
    def timeout(*_, **__):
        raise subprocess.TimeoutExpired("pytest", 30)
    monkeypatch.setattr(checks.subprocess, "run", timeout)
    result = checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)
    assert result["status"] == "TIMED_OUT"
    assert (tmp_path / "output" / "receipt.json").is_file()


def test_all_skipped_is_incomplete(local_sources, tmp_path, monkeypatch):
    root, _ = local_sources
    monkeypatch.setattr(checks.subprocess, "run", fake_child(skip=3))
    assert checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)["status"] == "INCOMPLETE"


def test_failed_child_without_xml_stays_failed(local_sources, tmp_path, monkeypatch):
    root, _ = local_sources
    monkeypatch.setattr(checks.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=4))
    result = checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)
    assert result["status"] == "FAILED" and result["errors"]


def test_inherited_selection_options_are_cleared(local_sources, tmp_path, monkeypatch):
    root, _ = local_sources
    monkeypatch.setenv("PYTEST_ADDOPTS", "-k some_subset")
    monkeypatch.setenv("PYTEST_PLUGINS", "unknown_plugin")
    child = fake_child()
    def run(command, **kwargs):
        assert "PYTEST_ADDOPTS" not in kwargs["env"]
        assert "PYTEST_PLUGINS" not in kwargs["env"]
        return child(command, **kwargs)
    monkeypatch.setattr(checks.subprocess, "run", run)
    assert checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)["status"] == "PASSED"


def test_git_failure_records_incomplete(local_sources, tmp_path, monkeypatch):
    root, _ = local_sources
    def unavailable(_):
        raise ValueError("Git unavailable")
    monkeypatch.setattr(checks, "git_info", unavailable)
    result = checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)
    assert result["status"] != "PASSED" and result["errors"]


def test_added_python_source_invalidates_green_run(local_sources, tmp_path, monkeypatch):
    root, _ = local_sources
    (root / "team_tools").mkdir()
    def add_source():
        (root / "team_tools/new_dependency.py").write_text("x = 1\n")
    monkeypatch.setattr(checks.subprocess, "run", fake_child(mutate=add_source))
    assert checks.run_checks(root, tmp_path / "output", "r05-candidate", 30)["status"] == "SOURCE_DRIFT"
