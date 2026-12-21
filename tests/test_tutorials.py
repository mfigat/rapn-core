"""Run the complete, named documentation snippets; fragments are explanatory."""

from __future__ import annotations

import ast
import csv
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.mc.config import load_mc_config
from rapn.mc.runner import run_monte_carlo
from rapn.simulation.runner import run_simulation

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def snippet(page, name):
    text = (DOCS / page).read_text()
    match = re.search(r"<!-- test: " + re.escape(name) + r" -->\n```\w+\n(.*?)\n```", text, re.S)
    assert match, f"Missing runnable snippet {page}: {name}"
    return match[1]


def command(script, directory):
    env = os.environ.copy()
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
    result = subprocess.run(
        ["bash", "-e", "-c", script],
        cwd=directory,
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return result


def test_first_execution_tutorial_verbatim(tmp_path):
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    for number in range(1, 5):
        command(snippet("getting-started.md", f"command-{number}"), tmp_path)
    with (tmp_path / "generated/first-mc/summary.csv").open() as stream:
        statuses = [r["status"] for r in csv.DictReader(stream)]
    assert statuses.count("completed") == 4
    assert statuses.count("timeout") == 2
    assert (tmp_path / "generated/my-first-model/MODEL.md").is_file()


def test_teaching_timed_tutorial_verbatim(tmp_path):
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    command(snippet("tutorials/from-petri-nets-to-rapn.md", "teaching-timed"), tmp_path)
    trace = json.loads((tmp_path / "generated/tutorial-t1/trace_04_timed/trace.json").read_text())
    assert trace["step_log"][-1]["marking"]["x"] == 3
    assert trace["step_log"][-1]["marking"]["idle"] == 1


def test_python_api_tutorial_verbatim(tmp_path):
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    result = command("python - <<'PY'\n" + snippet("api.md", "api-run") + "\nPY", tmp_path)
    assert "Ready=0, Done=1" in result.stdout
    assert (tmp_path / "generated/api-run/step_log.csv").is_file()


@pytest.mark.parametrize("name", ["minimal-model", "rover-model"])
def test_model_tutorial_complete_yaml(name, tmp_path):
    model = tmp_path / "net.yaml"
    model.write_text(snippet("tutorials/01-model-definition.md", name))
    sim = build_simulator_from_yaml(model, rng_seed=42)
    run_simulation(sim, steps=100)
    assert sim.marking["Done"] == 1
    if name == "rover-model":
        assert sim.marking["Failed"] == 0
        assert sim.marking["distance"] == pytest.approx(10)
        assert sim.marking["energy"] == pytest.approx(45)


def test_headless_tutorial_complete_config(tmp_path):
    exercise = tmp_path / "generated/tutorial-t5"
    shutil.copytree(ROOT / "examples/headless", tmp_path / "examples/headless")
    command(snippet("tutorials/02-headless-config.md", "headless-setup"), tmp_path)
    (exercise / "run.yaml").write_text(
        snippet("tutorials/02-headless-config.md", "headless-config")
    )
    command("rapn --config generated/tutorial-t5/run.yaml", tmp_path)
    output = exercise / "results/trace_net"
    with (output / "step_log.csv").open() as stream:
        steps = list(csv.DictReader(stream))
    final = ast.literal_eval(steps[-1]["marking"])
    assert final["Ready"] == 0 and final["Done"] == 2 and final["energy"] == 2
    assert {ast.literal_eval(row["marking"])["energy"] for row in steps} >= {10, 8, 6, 4, 2}
    with (output / "transition_execution_log.csv").open() as stream:
        executions = [row for row in csv.DictReader(stream) if row["name"] == "Work"]
    assert [(float(row["start_time"]), float(row["end_time"])) for row in executions] == [
        (0, 2),
        (2, 4),
    ]
    assert not (tmp_path / "generated/tutorial-t5/results/trace_net/trace.json").exists()
    command("rapn-doc generated/tutorial-t5/net.yaml --output MODEL.md", tmp_path)
    content = (tmp_path / "MODEL.md").read_text()
    assert "Work" in content and "Ready" in content and "Done" in content


def test_mc_tutorial_complete_config_and_model(tmp_path):
    (tmp_path / "net.yaml").write_text(snippet("tutorials/01-model-definition.md", "rover-model"))
    path = tmp_path / "mc.yaml"
    path.write_text(snippet("tutorials/04-monte-carlo.md", "mc-config"))
    config = load_mc_config(path)
    config.update(runs=1, output_dir=tmp_path / "results")
    result = run_monte_carlo(config)
    assert len(result.runs) == 6
    assert {r.parameters["speed"] for r in result.runs} == {1, 2, 3}
    assert {r.parameters["reliability"] for r in result.runs} == {0.9, 0.99}
    assert all(r.status in {"completed", "failed"} for r in result.runs)
    assert all(r.reported_values["final_energy"] == pytest.approx(45) for r in result.runs)
    assert (tmp_path / "results/report.html").is_file()


def test_campaign_tutorial_commands(tmp_path):
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    page = "tutorials/05-campaigns.md"
    command(snippet(page, "command-1"), tmp_path)
    command(snippet(page, "command-2"), tmp_path)
    summaries = list(tmp_path.rglob("campaign_summary.csv"))
    assert len(summaries) == 1
    with summaries[0].open() as stream:
        rows = list(csv.DictReader(stream))
    assert {r["scenario"] for r in rows} == {"premium_architecture", "simple_architecture"}


def test_external_project_tutorial_verbatim(tmp_path):
    checkout = tmp_path / "core"
    shutil.copytree(ROOT / "examples", checkout / "examples")
    shutil.copytree(ROOT / "scripts/models", checkout / "scripts/models")
    shutil.copyfile(ROOT / "LICENSE", checkout / "LICENSE")
    page = "tutorials/08-external-projects.md"
    command(snippet(page, "external-create"), checkout)
    project = tmp_path / "my-rapn-study"
    assert "ExecuteMission" in (project / "MODEL.md").read_text()
    # The generated study must work without the checkout used to create it.
    shutil.rmtree(checkout)
    for name in (
        "external-single",
        "external-state",
        "external-mc",
        "external-mc-results",
        "external-campaign",
        "external-comparison",
        "external-visual",
    ):
        command(snippet(page, name), project)
    html = (project / "generated/visual/trace_net/combined.html").read_text()
    assert "Plotly.newPlot" in html and "ExecuteMission" in html


def test_battery_walkthrough_copies_edits_and_runs(tmp_path, monkeypatch):
    monkeypatch.setenv("RAPN_ROOT", str(tmp_path))
    pytest.importorskip("matplotlib")
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    page = "tutorials/07-battery-cycle.md"
    shutil.copyfile(ROOT / "pyproject.toml", tmp_path / "pyproject.toml")
    command(snippet(page, "battery-working-directory"), tmp_path)
    command(snippet(page, "battery-copy"), tmp_path)
    custom = tmp_path / "generated/battery-models/net_custom.yaml"
    custom.write_text(
        custom.read_text().replace("battery_consumption_rate: 5.0", "battery_consumption_rate: 2.5")
    )
    result = command(snippet(page, "battery-custom-run"), tmp_path)
    assert "cycle complete at 30.2" in result.stdout
    assert "cycle complete at 23.2" in result.stdout
    page = "tutorials/07-battery-variable-rates.md"
    command(snippet(page, "battery-extended-copy"), tmp_path)
    extended = tmp_path / "generated/battery-models/net_extended.yaml"
    extended.write_text(snippet(page, "battery-extended-model"))
    import yaml

    assert yaml.safe_load(extended.read_text()) == yaml.safe_load(
        (ROOT / "examples/monte_carlo/03_battery_charging/net_extended.yaml").read_text()
    )
    result = command(snippet(page, "battery-extended-run"), tmp_path)
    assert "cycle complete at 37.2" in result.stdout
    assert "cycle complete at 32.2" in result.stdout
    assert "constant-speed-2: charging at 5.1, cycle complete at 29.2" in result.stdout
    output = tmp_path / "generated/battery-extended"
    with (output / "summary.csv").open() as stream:
        summary = list(csv.DictReader(stream))
    assert {row["scenario"] for row in summary} == {
        "constant-speed",
        "constant-speed-1.5",
        "constant-speed-2",
        "changing-speed",
    }
    for name, speed in [
        ("constant-speed", 1),
        ("constant-speed-1.5", 1.5),
        ("constant-speed-2", 2),
    ]:
        with (output / f"{name}.csv").open() as stream:
            trace = list(csv.DictReader(stream))
        assert {float(row["speed"]) for row in trace} == {0, speed}
        assert float(trace[-1]["fully_recharged"]) == 1
    assert (output / "battery-extended.png").read_bytes().startswith(b"\x89PNG")
    with (output / "changing-speed.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert {float(row["speed"]) for row in rows} == {0, 1, 2}
    assert float(rows[-1]["fully_recharged"]) == 1
    # Editing the copy must never change the distributed original.
    original = tmp_path / "examples/monte_carlo/03_battery_charging/net.yaml"
    assert "battery_consumption_rate: 5.0" in original.read_text()


def test_battery_modular_walkthrough(tmp_path, monkeypatch):
    pytest.importorskip("matplotlib")
    monkeypatch.setenv("RAPN_ROOT", str(tmp_path))
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    page = "tutorials/07-battery-modules.md"
    command(snippet(page, "battery-modular-directory"), tmp_path)
    command(snippet(page, "battery-modular-create-files"), tmp_path)
    folder = tmp_path / "generated/battery-models/modular"
    assert all(
        (folder / name).read_text() == ""
        for name in ("net.yaml", "mobility.yaml", "charging.yaml", "control.yaml")
    )
    for name, marker in [
        ("net.yaml", "main"),
        ("mobility.yaml", "mobility"),
        ("charging.yaml", "charging"),
        ("control.yaml", "control"),
    ]:
        content = snippet(page, f"battery-modular-{marker}")
        (folder / name).write_text(content)
        assert (
            content.strip()
            == (ROOT / "examples/monte_carlo/03_battery_charging/modular" / name)
            .read_text()
            .strip()
        )
    check = command(snippet(page, "battery-modular-check-files"), tmp_path)
    assert check.stdout.splitlines() == [
        "Ready: net.yaml",
        "Ready: mobility.yaml",
        "Ready: charging.yaml",
        "Ready: control.yaml",
    ]
    command(snippet(page, "battery-modular-run"), tmp_path)
    command(snippet(page, "battery-modular-reference"), tmp_path)
    result = command(snippet(page, "battery-modular-diff"), tmp_path)
    assert result.stdout == ""


def test_tutorial_ids_and_navigation_match_destination_titles():
    pages = {}
    for path in (DOCS / "tutorials").glob("*.md"):
        match = re.match(r"# T(\d+)\.", path.read_text())
        if match:
            number = int(match[1])
            assert number not in pages, f"Duplicate tutorial ID T{number}"
            pages[number] = path
    assert set(pages) == set(range(1, 16))
    for number, path in pages.items():
        text = path.read_text()
        assert not re.search(r"(?i)\btutorial [0-9]+", text), path.name
        for label, target in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", text):
            match = re.search(r"\bT(\d+)\b", label)
            if match and not target.startswith(("https:", "http:", "#")):
                destination = (path.parent / target.split("#")[0]).resolve()
                assert destination == pages[int(match[1])].resolve(), (path.name, label, target)
        for direction, adjacent in (("Previous", number - 1), ("Next", number + 1)):
            links = re.findall(r"\[" + direction + r": T(\d+)\.", text)
            assert links == ([str(adjacent)] if adjacent in pages else []), path.name
