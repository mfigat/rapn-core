"""Protect existing work when creating projects and running the headless demo."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("kind", ["directory", "file", "symlink", "dangling_symlink"])
@pytest.mark.parametrize("script", ["generator", "demo"])
def test_scripts_refuse_existing_paths_without_changing_them(tmp_path, kind, script):
    target = tmp_path / "previous-results"
    if kind == "directory":
        target.mkdir()
        marker = target / "keep.txt"
    elif kind in {"symlink", "dangling_symlink"}:
        original = tmp_path / "original"
        if kind == "symlink":
            original.mkdir()
        try:
            target.symlink_to(original, target_is_directory=True)
        except OSError:
            pytest.skip("Symbolic links unavailable")
        marker = original / "keep.txt" if kind == "symlink" else tmp_path / "keep.txt"
    else:
        marker = target
    marker.write_text("Preserve previous work\n")
    command = (
        [sys.executable, str(ROOT / "scripts/models/create_campaign_project.py")]
        if script == "generator"
        else ["bash", str(ROOT / "scripts/demo/run_headless_demo.sh")]
    )
    result = subprocess.run(command + [str(target)], capture_output=True, text=True, timeout=30)
    assert result.returncode != 0
    assert marker.read_text() == "Preserve previous work\n"
    if "symlink" in kind:
        assert target.is_symlink()


def test_headless_demo_writes_to_new_directory(tmp_path):
    output = tmp_path / "new-results"
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/demo/run_headless_demo.sh"), str(output)],
        env={**os.environ, "PYTHON": sys.executable},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (output / "trace_net/step_log.csv").is_file()
