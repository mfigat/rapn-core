from __future__ import annotations

import csv
from pathlib import Path

import pytest

from rapn import run_simulation as run_public_simulation
from rapn.core.simulation_trace import SimulationTrace
from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation


def _directory_size(path: Path) -> int:
    return sum(file.stat().st_size for file in path.rglob("*") if file.is_file())


def test_compact_trace_keeps_final_terminated_state(simple_model_path):
    sim = build_simulator_from_yaml(simple_model_path)
    sim.configure_trace(
        step_log_interval=10,
        record_execution_markings=False,
        record_blocked_transitions=False,
    )

    sim.log_current_step_state()
    run_simulation(sim, steps=20)

    assert sim.terminated
    assert sim._trace.step_log[0]["step"] == 0
    assert sim._trace.step_log[-1]["step"] == sim.step_index
    assert sim._trace.step_log[-1]["marking"] == sim.marking


def test_compact_trace_keeps_final_state_at_step_limit(repo_root):
    model = (
        repo_root
        / "src"
        / "rapn"
        / "templates"
        / "05_advanced"
        / "03_multi_robot_charging_two_A_one_B"
        / "main.yaml"
    )

    sim = build_simulator_from_yaml(model)
    sim.configure_trace(
        step_log_interval=10,
        record_execution_markings=False,
        record_blocked_transitions=False,
    )

    sim.log_current_step_state()
    run_simulation(sim, steps=7)

    assert sim.step_index == 7
    assert sim._trace.step_log[0]["step"] == 0
    assert sim._trace.step_log[-1]["step"] == 7
    assert sim._trace.step_log[-1]["marking"] == sim.marking
    assert [entry["step"] for entry in sim._trace.step_log] == [0, 7]


def test_execution_markings_can_be_disabled(simple_model_path):
    sim = build_simulator_from_yaml(simple_model_path)
    sim.configure_trace(record_execution_markings=False)

    sim.log_current_step_state()
    run_simulation(sim, steps=20)

    transition_entries = [
        entry
        for entry in sim._trace.transition_execution_log
        if entry.get("event_type") == "transition"
    ]
    assert transition_entries
    assert all(entry.get("initial_marking") is None for entry in transition_entries)
    assert all(entry.get("final_marking") is None for entry in transition_entries)


def test_public_runner_preserves_final_sample_and_return_value(repo_root):
    model = repo_root / "examples/monte_carlo/03_battery_charging/net.yaml"
    sim = build_simulator_from_yaml(model)
    sim.configure_trace(step_log_interval=10)
    sim.log_current_step_state()

    assert run_public_simulation(sim, max_steps=7) is sim
    assert sim.step_index == 7 and not sim.terminated
    trace = sim.get_trace_dict()["step_log"]
    assert [row["step"] for row in trace] == [0, 7]
    assert trace[-1]["marking"] == sim.marking
    assert trace[-1]["time"] == sim.time


def test_trace_json_is_opt_in(simple_model_path, tmp_path):
    sim = build_simulator_from_yaml(simple_model_path)
    run_simulation(sim, steps=5)

    compact_dir = tmp_path / "compact"
    sim.save_trace_data(compact_dir)
    assert not (compact_dir / "trace.json").exists()

    full_dir = tmp_path / "with_json"
    sim.save_trace_data(full_dir, save_json=True)
    assert (full_dir / "trace.json").exists()


def test_execution_log_trimming_preserves_running_entries():
    trace = SimulationTrace(record_execution_markings=False)

    for transition_id in range(10):
        trace.log_transition_started(
            transition_id=transition_id,
            name=f"t{transition_id}",
            start_time=float(transition_id),
            duration=1.0,
            marking={"A": 1},
        )
        if transition_id != 2:
            trace.log_transition_finished(
                transition_id=transition_id,
                end_time=float(transition_id + 1),
                status="completed",
                marking={"A": 1},
            )

    trace.trim_execution_log(max_entries=4)

    assert any(
        entry.get("id") == 2 and entry.get("end_time") is None
        for entry in trace.transition_execution_log
    )

    trace.log_transition_finished(
        transition_id=2,
        end_time=20.0,
        status="completed",
        marking={"A": 1},
    )
    assert not any(entry.get("name") == "UNKNOWN" for entry in trace.transition_execution_log)


@pytest.mark.slow
def test_long_multi_robot_trace_stays_bounded(repo_root, tmp_path):
    """Regression test for trace growth in the three-robot template.

    Ten thousand simulation steps used to produce large duplicated traces when
    every marking, blocked transition, and JSON copy were saved.  Compact trace
    settings should keep the generated CSV artifacts comfortably below 3 MiB.
    """

    model = (
        repo_root
        / "src"
        / "rapn"
        / "templates"
        / "05_advanced"
        / "03_multi_robot_charging_two_A_one_B"
        / "main.yaml"
    )

    sim = build_simulator_from_yaml(model)
    sim.configure_trace(
        step_log_interval=10,
        record_execution_markings=False,
        record_blocked_transitions=False,
        record_failed_transitions=True,
    )

    sim.log_current_step_state()
    run_simulation(sim, steps=10_000)

    trace_dir = tmp_path / "trace"
    sim.save_trace_data(trace_dir)

    assert not (trace_dir / "trace.json").exists()
    assert len(sim._trace.step_log) <= 1_002
    assert len(sim._trace.blocked_transitions_log) == 0

    max_total_bytes = 3 * 1024 * 1024
    assert _directory_size(trace_dir) < max_total_bytes

    with (trace_dir / "transition_execution_log.csv").open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows
    assert all(row["initial_marking"] == "None" for row in rows)
    assert all(row["final_marking"] == "None" for row in rows)
