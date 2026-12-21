"""Static teaching assets must remain tied to real engine executions."""

import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "docs/assets/interactive"


def generator():
    spec = importlib.util.spec_from_file_location(
        "tutorial_generator", ROOT / "scripts/validation/build_interactive_tutorials.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_all_recordings_reproduce_and_inputs_match(tmp_path):
    saved = json.loads((ASSETS / "data.json").read_text())
    rebuilt = generator().generate(tmp_path / "assets")
    assert rebuilt == saved
    for name, digest in saved["hashes"].items():
        assert hashlib.sha256((ASSETS / name).read_bytes()).hexdigest() == digest
    for rows in saved["experiments"].values():
        assert len(rows) == 100
        assert len({r["run_id"] for r in rows}) == 100
        assert all(r["resource_error"] == 0 and r["energy"] >= -1e-9 for r in rows)


@pytest.mark.parametrize("capacity", [30, 40, 50, 100])
@pytest.mark.parametrize(
    "profile,speed,rate,travel",
    [
        ("standard", 1.0, 2.0, 10.0),
        ("quadratic", 0.5, 1.25, 20.0),
        ("quadratic", 1.0, 2.0, 10.0),
        ("quadratic", 2.0, 5.0, 5.0),
    ],
)
@pytest.mark.parametrize("delta_t", [0.5, 0.1, 0.05])
def test_mission_matches_independent_budget_and_clock(
    capacity, profile, speed, rate, travel, delta_t
):
    module = generator()
    recording = module.replay(
        ASSETS / "models" / f"{module.mission_key(capacity, profile, delta_t, speed)}.yaml"
    )
    frames, events = recording["frames"], recording["events"]
    delivered = capacity >= 2 * travel * rate + 5
    end_time = (2 * travel if delivered else travel) + 5
    final_energy = capacity - ((2 * travel if delivered else travel) * rate + 5)
    assert frames[-1]["time"] == pytest.approx(end_time)
    assert frames[-1]["marking"]["Delivered"] == int(delivered)
    assert frames[-1]["marking"]["energy"] == pytest.approx(final_energy)
    assert len(frames) == round(end_time / delta_t) + 1
    assert [e["name"] for e in events] == (
        ["Drive", "Collect", "Return"] if delivered else ["Drive", "Collect"]
    )
    for event, start, end in zip(
        events, [0, travel, travel + 5], [travel, travel + 5, 2 * travel + 5], strict=False
    ):
        assert event["start"] == pytest.approx(start)
        assert event["end"] == pytest.approx(end)
    for frame in frames:
        t = frame["time"]
        expected = capacity - rate * min(t, travel) - min(max(t - travel, 0), 5)
        if delivered:
            expected -= rate * min(max(t - travel - 5, 0), travel)
        assert frame["marking"]["energy"] == pytest.approx(expected)
        for active in frame["executing"]:
            assert -1e-8 <= active["duration"] - (t - active["start"]) <= active["duration"]


def test_downloaded_bundle_runs_documented_commands(tmp_path):
    """Use the actual ZIP and copyable documentation, outside the source checkout."""
    import os
    import re
    import subprocess
    import sys

    def snippet(page, name):
        text = (ROOT / "docs/tutorials" / page).read_text()
        return re.search(r"<!-- test: " + name + r" -->\n```bash\n(.*?)\n```", text, re.S)[1]

    script = "\n".join(
        [
            "set -eu",
            snippet("09-interactive-mission.md", "mission-unpack"),
            snippet("09-interactive-mission.md", "mission-run"),
            snippet("09-interactive-mission.md", "mission-results"),
            snippet("10-interactive-architectures.md", "architecture-run"),
            snippet("10-interactive-architectures.md", "architecture-results"),
            snippet("09-interactive-mission.md", "mission-speed-model"),
        ]
    )
    env = dict(os.environ, RAPN_ROOT=str(ROOT), TMPDIR=str(tmp_path))
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
    result = subprocess.run(
        ["bash", "-c", script], cwd=tmp_path, env=env, capture_output=True, text=True, timeout=120
    )
    assert result.returncode == 0, result.stdout + result.stderr
    for expected in [
        "Tutorial inputs: ready",
        "sufficient: time=25.0 s, Delivered=1, energy=5.0",
        "limited: time=15.0 s, Delivered=0, energy=5.0",
        "battery-100: 0/100 successful missions",
        "solar-100: 0/100 successful missions",
        "rtg-100: 85/100 successful missions",
        "battery-200: 0/100 successful missions",
        "solar-200: 40/100 successful missions",
        "rtg-200: 85/100 successful missions",
    ]:
        assert expected in result.stdout

    import ast
    import csv

    trace = next(tmp_path.glob("rapn-speed.*/results/trace_mission/step_log.csv"))
    with trace.open() as stream:
        final = list(csv.DictReader(stream))[-1]
    marking = ast.literal_eval(final["marking"])
    assert float(final["time"]) == pytest.approx(15.0)
    assert marking["Delivered"] == 1
    assert marking["energy"] == pytest.approx(5.0)


def test_quadratic_speed_parameters_control_both_duration_and_rate(tmp_path):
    import yaml

    from rapn.io.yaml_loader import build_simulator_from_yaml

    path = tmp_path / "model.yaml"
    path.write_text(yaml.safe_dump(generator().mission_model(60, "quadratic", 0.05, 2)))
    sim = build_simulator_from_yaml(path)
    assert sim.marking["v"] == 2
    for name in ("Drive", "Return"):
        assert sim.transitions[name].duration == 5
        assert sim.transitions[name].resource_rates["energy"] == -5
