"""Execute every example model and run configuration with bounded workloads."""

from __future__ import annotations

import csv
import itertools
import math
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.mc.config import load_mc_config
from rapn.mc.runner import run_monte_carlo
from rapn.simulation.runner import run_simulation

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
YAML_FILES = sorted(EXAMPLES.rglob("*.yaml"))
# Included fragments execute through their parent model, not as standalone nets.
INCLUDED = {
    (path.parent / relative).resolve()
    for path in YAML_FILES
    for relative in yaml.safe_load(path.read_text()).get("includes", [])
}
MODELS = [
    p
    for p in YAML_FILES
    if (
        "transitions" in yaml.safe_load(p.read_text())
        or "includes" in yaml.safe_load(p.read_text())
    )
    and p.resolve() not in INCLUDED
]
RUNS = sorted(EXAMPLES.rglob("run.yaml"))
MC = sorted(EXAMPLES.rglob("mc*.yaml"))
SCENES = sorted(EXAMPLES.rglob("scene*.yaml"))
CAMPAIGNS = sorted(EXAMPLES.rglob("campaign.yaml"))


def test_every_example_yaml_has_an_execution_test():
    covered = set(MODELS + RUNS + MC + SCENES + CAMPAIGNS) | INCLUDED
    # The ROS binding is checked against its model in test_ros2_example.py.
    covered.add(EXAMPLES / "ros2" / "bindings.yaml")
    assert set(YAML_FILES) - covered == set(), "Add an execution test for each new config kind"


@pytest.mark.parametrize("model", MODELS, ids=lambda p: str(p.relative_to(EXAMPLES)))
def test_example_model_executes(model):
    sim = build_simulator_from_yaml(model, rng_seed=42)
    run_simulation(sim, steps=100)
    assert sim.time > 0
    assert sim.transitions
    assert all(math.isfinite(float(value)) for value in sim.marking.values())
    if model.parent.name == "01_minimal":
        assert sim.marking["Ready"] == 0
        assert sim.marking["Done"] == 1
    if model.parent.name == "02_resources":
        assert sim.marking["Done"] == 2
        assert sim.marking["energy"] == pytest.approx(2)


@pytest.mark.parametrize("config", RUNS, ids=lambda p: str(p.relative_to(EXAMPLES)))
def test_headless_example_writes_trace_and_requested_reports(config, tmp_path):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "rapn.client.cli",
            "--config",
            str(config),
            "--output-dir",
            str(tmp_path),
            "--trace-detail",
            "full",
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    trace = tmp_path / "trace_net"
    with (trace / "step_log.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert rows and "Done" in rows[-1]["marking"]
    with (trace / "transition_execution_log.csv").open() as stream:
        completed = [r for r in csv.DictReader(stream) if r["status"] == "completed"]
    assert completed
    if config.parent.name == "02_resources":
        assert len(completed) == 2
        for name in ("timeline.html", "marking.html", "combined.html"):
            html = (trace / name).read_text()
            assert "Plotly.newPlot" in html
            assert ("energy" if name == "marking.html" else "Work") in html
        assert "Warning:" not in result.stdout


@pytest.mark.parametrize("path", MC, ids=lambda p: str(p.relative_to(EXAMPLES)))
def test_monte_carlo_examples_exercise_every_parameter_combination(path, tmp_path):
    config = load_mc_config(path)
    config.update(runs=1, steps=min(100, config["steps"]), workers=1, output_dir=tmp_path)
    small = "monte_carlo" in path.parts
    config["report"] = {"html": small, "analysis": small, "plots": False}
    parameters = config["parameters"]
    expected = list(itertools.product(*(p["values"] for p in parameters)))
    result = run_monte_carlo(config)
    actual = [tuple(r.parameters[p["name"]] for p in parameters) for r in result.runs]
    assert sorted(actual) == sorted(expected)
    assert all(0 < r.executed_steps <= config["steps"] for r in result.runs)
    assert all(math.isfinite(r.final_time) for r in result.runs)
    assert all(r.status in {"completed", "failed", "timeout", "terminated"} for r in result.runs)
    with (tmp_path / "summary.csv").open() as stream:
        assert len(list(csv.DictReader(stream))) == len(expected)
    if small:
        assert (tmp_path / "report.html").stat().st_size > 1000
        assert (tmp_path / "stats.json").is_file()
    if path.parent.name == "01_transition_duration":
        assert [r.status for r in result.runs] == ["completed", "completed", "timeout"]


def test_time_step_example_preserves_analytic_resource_cost():
    result = subprocess.run(
        [sys.executable, str(EXAMPLES / "time_step" / "run.py")],
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    rows = list(csv.DictReader(result.stdout.splitlines()))
    assert len(rows) == 4
    for row in rows:
        event = float(row["event_completion_s"])
        observed = float(row["step_end_observation_s"])
        step = float(row["delta_t_s"])
        assert observed >= event
        assert observed - event <= step + 1e-8
        assert float(row["final_energy_j"]) == pytest.approx(9.55)
