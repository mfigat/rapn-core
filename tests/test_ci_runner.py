"""Prevent false CI success from missing files, workflow drift or partial checks."""

import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ci_runner", ROOT / "scripts/validation/check_ci.py")
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


@pytest.fixture
def repository(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", str(root)], check=True, capture_output=True)
    (root / "model.txt").write_text("original")
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.org",
            "commit",
            "-m",
            "fixture",
        ],
        check=True,
        capture_output=True,
    )
    return root


def test_snapshot_contains_working_edits_and_staged_files(repository, tmp_path):
    (repository / "model.txt").write_text("edited")
    (repository / "new.csv").write_text("new")
    subprocess.run(["git", "-C", str(repository), "add", "new.csv"], check=True)
    target = tmp_path / "snapshot"
    record = runner.snapshot(repository, target, [])
    assert (target / "model.txt").read_text() == "edited"
    assert (target / "new.csv").read_text() == "new"
    assert set(record["files_sha256"]) == {"model.txt", "new.csv"}
    assert (repository / "model.txt").read_text() == "edited"


def test_untracked_files_require_staging_or_exact_exclusion(repository, tmp_path):
    (repository / "notes.txt").write_text("private")
    with pytest.raises(ValueError, match="Stage new release files"):
        runner.snapshot(repository, tmp_path / "blocked", [])
    runner.snapshot(repository, tmp_path / "allowed", ["notes.txt"])
    assert not (tmp_path / "allowed/notes.txt").exists()


def test_snapshot_preserves_deletion(repository, tmp_path):
    (repository / "model.txt").unlink()
    record = runner.snapshot(repository, tmp_path / "deleted", [])
    assert record["files_sha256"] == {}


def test_ci_config_reads_versions_and_rejects_new_uncovered_commands(tmp_path):
    shutil.copytree(ROOT / ".github", tmp_path / ".github")
    versions, node, docs_python = runner.ci_config(tmp_path)
    assert versions and node and docs_python
    path = tmp_path / ".github/workflows/ci.yml"
    config = yaml.safe_load(path.read_text())
    config["jobs"]["tests"]["steps"].append({"run": "python additional_check.py"})
    path.write_text(yaml.safe_dump(config))
    with pytest.raises(ValueError, match="CI commands changed"):
        runner.ci_config(tmp_path)


@pytest.mark.parametrize("native,code,expected", [(True, 0, 2), (True, 1, 1), (False, 1, 1)])
def test_partial_or_failed_jobs_never_report_pass(tmp_path, monkeypatch, native, code, expected):
    monkeypatch.setattr(runner, "require_space", lambda *a: None)
    monkeypatch.setattr(runner, "snapshot", lambda *a: {})
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    monkeypatch.setattr(runner, "ci_config", lambda *a: ([version], "24", version))
    monkeypatch.setattr(runner.shutil, "which", lambda *a: None)
    monkeypatch.setattr(runner.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=code))
    output = tmp_path / "evidence"
    args = ["--output", str(output)] + (["--native"] if native else [])
    assert runner.main(args) == expected
    summary = json.loads((output / "summary.json").read_text())
    assert summary["status"] == ("INCOMPLETE" if expected == 2 else "FAIL")


@pytest.mark.parametrize(
    "free_gib,required,allowed", [(8, 10, False), (10, 10, True), (1, 2, False)]
)
def test_space_check_fails_before_starting_jobs(tmp_path, monkeypatch, free_gib, required, allowed):
    monkeypatch.setattr(
        runner.shutil, "disk_usage", lambda p: SimpleNamespace(free=free_gib * 1024**3)
    )
    if allowed:
        runner.require_space(tmp_path, required)
    else:
        with pytest.raises(ValueError, match="Not enough free space"):
            runner.require_space(tmp_path, required)


def test_full_disk_during_summary_does_not_raise_another_exception(tmp_path, monkeypatch, capsys):
    def full_disk(*args, **kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(Path, "write_text", full_disk)
    assert not runner.write_summary(tmp_path, {"status": "FAIL"})
    assert "Cannot save CI summary" in capsys.readouterr().err
