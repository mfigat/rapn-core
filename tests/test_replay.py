import copy
import json
from pathlib import Path

import pytest

from rapn.engine import RAPNSimulator
from rapn.visualization.replay import load_replay, load_topology

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/replay"
MISSION = ROOT / "examples/headless/03_resource_accounting/mission.yaml"
BATTERY = ROOT / "examples/monte_carlo/03_battery_charging/net.yaml"


def changed(tmp_path, mutate, fixture="mission"):
    data = json.loads((FIXTURES / f"{fixture}.json").read_text())
    mutate(data)
    path = tmp_path / "trace.json"
    path.write_text(json.dumps(data))
    return path


def test_exact_mission_and_battery(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Replay attempted simulation")

    monkeypatch.setattr(RAPNSimulator, "step", forbidden)
    for model, fixture, count in [(MISSION, "mission", 17), (BATTERY, "battery", 153)]:
        replay = load_replay(model, FIXTURES / f"{fixture}.json")
        assert len(replay.steps) == count
        for state in replay.steps:
            assert replay.state_at(state["time"])["marking"] == state["marking"]
        assert load_replay(model, FIXTURES / f"{fixture}.json").events == replay.events
    mission = load_replay(MISSION, FIXTURES / "mission.json")
    assert [(e["name"], e["start_time"], e["end_time"]) for e in mission.executions] == [
        ("Drive", 0, 3),
        ("Collect", 3, 5),
        ("Return", 5, 8),
    ]
    assert mission.state_at(2.99)["marking"]["AtSample"] == 0
    assert mission.state_at(3)["marking"]["AtSample"] == 1
    assert mission.state_at(8)["marking"]["energy"] == 4
    assert mission.topology.limits["energy"] == (0, 18)
    assert mission.events[-1]["kind"] == "terminated"
    battery = load_replay(BATTERY, FIXTURES / "battery.json")
    assert battery.end_time == pytest.approx(15.2)
    assert battery.steps[-1]["marking"]["battery"] == 100
    assert battery.steps[-1]["marking"]["fully_recharged"] == 1
    assert battery.topology.limits == {}
    assert any(e["kind"] == "blocked" and e["reason"] for e in battery.events)


@pytest.mark.parametrize(
    "mutation",
    [
        lambda d: d["step_log"].pop(0),
        lambda d: d["step_log"].pop(3),
        lambda d: d["step_log"][2].update(time=-1),
        lambda d: d["step_log"][1]["marking"].update(energy=float("nan")),
        lambda d: d["step_log"][1].update(active_transitions=["missing"]),
        lambda d: d["step_log"][1].update(fired_transition_ids=[999]),
        lambda d: d["step_log"][0]["marking"].update(energy=99),
        lambda d: d["transition_execution_log"][0].update(name="missing"),
        lambda d: d["transition_execution_log"][0].update(end_time=-2),
        lambda d: d.pop("blocked_transitions_log"),
    ],
)
def test_rejects_bad_trace(tmp_path, mutation):
    with pytest.raises(ValueError):
        load_replay(MISSION, changed(tmp_path, mutation))


def test_active_end_concurrency_and_short_event(tmp_path):
    def mutate(d):
        d["step_log"] = d["step_log"][:3]
        e = d["transition_execution_log"][0]
        e.update(end_time=None, status="running", final_marking=None)
        other = copy.deepcopy(e)
        other["id"] = 42
        short = copy.deepcopy(e)
        short.update(id=43, start_time=0.2, end_time=0.3, status="completed")
        d["transition_execution_log"] = [e, other, short]

    r = load_replay(MISSION, changed(tmp_path, mutate))
    assert [e["id"] for e in r.active_at(1)] == [0, 42]
    assert [e["id"] for e in r.active_at(0.25)] == [0, 42, 43]
    assert [e["time"] for e in r.events if e["id"] == 43] == [0.2, 0.3]


def test_failure_distinct_from_block(tmp_path):
    def mutate(d):
        d["failed_transitions_log"] = [
            dict(
                time=0.5,
                transition="Drive",
                reason="Selected transition failed to start",
                marking=d["step_log"][1]["marking"],
            )
        ]
        d["blocked_transitions_log"] = [
            dict(
                time=0.5,
                transition="Return",
                reason="resource reservation",
                marking=d["step_log"][1]["marking"],
            )
        ]

    r = load_replay(MISSION, changed(tmp_path, mutate))
    assert {e["kind"] for e in r.events if e["time"] == 0.5} == {"failed", "blocked"}


def test_safe_includes_never_evaluate(tmp_path, monkeypatch):
    import rapn.io.yaml_loader as loader

    monkeypatch.setattr(loader, "eval_expr", lambda *a: pytest.fail("Expression evaluated"))
    (tmp_path / "part.yaml").write_text(
        MISSION.read_text().replace("energy: -2.0", "energy: '1 / 0'")
    )
    (tmp_path / "net.yaml").write_text("includes: [part.yaml]\n")
    assert load_topology(tmp_path / "net.yaml").limits["energy"] == (0, 18)


def test_cli_help_no_optional_dependencies():
    import subprocess
    import sys

    program = """
import sys
class Block:
    def find_spec(self, fullname, *args):
        if fullname.split('.')[0] in {'manim','graphviz','pygame','matplotlib'}:
            raise AssertionError('optional import: '+fullname)
sys.meta_path.insert(0, Block())
from rapn.client.animate_cli import main
main(['--help'])
"""
    assert subprocess.run([sys.executable, "-c", program], capture_output=True).returncode == 0


def test_saved_stochastic_execution_repeats_without_engine(tmp_path, monkeypatch):
    import random

    from rapn.io.yaml_loader import build_simulator_from_yaml

    model = tmp_path / "random.yaml"
    model.write_text(
        MISSION.read_text().replace(
            "duration: 3.0", "duration: 3.0\n  sigma: 0.4\n  distribution: normal"
        )
    )
    random.seed(19)
    sim = build_simulator_from_yaml(model, rng_seed=19)
    sim.log_current_step_state(force=True)
    for _ in range(25):
        if sim.is_terminated():
            break
        sim.step()
    trace = tmp_path / "random.json"
    trace.write_text(json.dumps(sim.get_trace_dict()))

    def forbidden(*args, **kwargs):
        pytest.fail("Replay called the simulator")

    monkeypatch.setattr(RAPNSimulator, "step", forbidden)
    monkeypatch.setattr(random, "random", forbidden)
    first, second = load_replay(model, trace), load_replay(model, trace)
    assert first.events == second.events
    assert first.steps == second.steps
    assert first.executions[0]["duration"] != 3.0


def test_cli_invalid_trace_preserves_movie(tmp_path):
    from rapn.client.animate_cli import main

    movie = tmp_path / "prior.mp4"
    movie.write_bytes(b"author movie")
    trace = tmp_path / "bad.json"
    trace.write_text("{}")
    assert main([str(MISSION), "--trace", str(trace), "--output", str(movie)]) == 1
    assert movie.read_bytes() == b"author movie"
    assert not list(tmp_path.glob(".rapn-render-*"))


def test_invalid_optional_number_rejected(tmp_path):
    with pytest.raises(ValueError, match="Non-finite"):
        load_replay(
            MISSION,
            changed(
                tmp_path, lambda d: d["transition_execution_log"][0].update(duration=float("inf"))
            ),
        )
