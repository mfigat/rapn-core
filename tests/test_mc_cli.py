"""Exercise CLI worker overrides through real Monte Carlo executions."""

import json
import sys

import pytest

from rapn.client import mc_cli


@pytest.mark.parametrize(
    ("configured", "argument", "expected"),
    [
        (None, None, 1),
        (2, None, 2),
        (2, "1", 1),
        (1, "2", 2),
        (1, "auto", 2),
        (2, "auto-1", 1),
        (2, "auto-20", 1),
        (1, "auto-0", 2),
    ],
)
def test_cli_worker_precedence_and_execution(
    tmp_path, simple_model_path, monkeypatch, configured, argument, expected
):
    monkeypatch.setattr("rapn.mc.runner.os.cpu_count", lambda: 2)
    output = tmp_path / "results"
    config = {
        "model": str(simple_model_path),
        "output_dir": str(output),
        "runs": 4,
        "steps": 5,
        "seed": 42,
        "save_final_marking": True,
    }
    if configured is not None:
        config["workers"] = configured
    config_path = tmp_path / "mc.yaml"
    config_path.write_text(json.dumps(config))
    argv = ["rapn-mc", "--config", str(config_path), "--no-html", "--no-analysis"]
    if argument is not None:
        argv.extend(["--workers", argument])
    monkeypatch.setattr(sys, "argv", argv)
    mc_cli.main()

    stats = json.loads((output / "stats.json").read_text())
    assert stats["runtime_metadata"]["workers"] == expected
    runs = json.loads((output / "summary.json").read_text())
    assert len(runs) == 4
    assert all(run["status"] == "completed" for run in runs)
    assert all(run["final_marking"]["Done"] == 1 for run in runs)
    assert json.loads(config_path.read_text()) == config


@pytest.mark.parametrize("value", ["0", "-1", "1.5", "bad", "auto-x", "auto--1", "", "auto-1.5"])
def test_invalid_worker_option_fails_before_loading_model(value, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["rapn-mc", "--config", "not-loaded.yaml", "--workers", value])
    with pytest.raises(SystemExit) as exc:
        mc_cli.main()
    assert exc.value.code == 2
    error = capsys.readouterr().err
    assert "workers must be a positive integer, auto, or auto-N" in error
    assert "Traceback" not in error
