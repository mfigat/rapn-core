import math

import pytest
import yaml

from rapn.core.timed_petri_net import RAPNSimulator, Transition
from rapn.io.yaml_loader import build_simulator_from_yaml


def simulator(**overrides):
    spec = dict(
        name="Navigate",
        input_arcs={"Ready": 1},
        output_arcs={"Arrived": 1},
        completion_failure_output_arcs={"Failed": 1},
        duration=10.0,
        completion_mode="external",
        resource_rates={"Energy": -2.0},
        resource_limits={"Energy": (0.0, 100.0)},
        inhibitor_arcs={"Stop": 1},
    )
    spec.update(overrides)
    t = Transition(**spec)
    sim = RAPNSimulator(
        marking={"Ready": 1, "Arrived": 0, "Failed": 0, "Energy": 100.0, "Stop": 0},
        transitions={"Navigate": t},
        delta_t=0.1,
        record_trace=True,
    )
    sim.step()
    return sim


def test_pending_is_native_active_and_outputs_wait_for_result():
    sim = simulator()
    execution = sim.active_transitions[0].id
    for _ in range(150):
        sim.step()
    assert sim.marking["Ready"] == 0 and sim.marking["Arrived"] == 0
    assert sim.resource_reservations()["Energy"] == 20
    assert sim.advance_external(execution, 3)
    assert sim.marking["Energy"] == 94 and sim.resource_reservations()["Energy"] == 14
    assert sim.advance_external(execution, 3) and sim.marking["Energy"] == 94
    assert sim.complete_external(execution, succeeded=True)
    assert sim.marking["Arrived"] == 1 and sim.resource_reservations()["Energy"] == 0
    assert not sim.complete_external(execution, succeeded=True)
    assert not sim.complete_external(execution, succeeded=False)
    assert sim.marking["Arrived"] == 1 and sim.marking["Failed"] == 0


def test_reservation_blocks_competing_native_execution_then_releases():
    sim = simulator()
    execution = sim.active_transitions[0].id
    other = Transition(
        "Other",
        {"OtherReady": 1},
        {"OtherDone": 1},
        duration=1,
        resource_rates={"Energy": -85},
        resource_limits={"Energy": (0, 100)},
    )
    sim.transitions["Other"] = other
    sim.marking["OtherReady"] = 1
    sim.snapshot_marking = sim.marking.copy()
    sim.check_enabled_for_next_step()
    sim.step()
    assert sim.marking["OtherReady"] == 1
    sim.advance_external(execution, 3)
    sim.complete_external(execution, succeeded=True)
    sim.step()
    assert sim.marking["OtherReady"] == 0


@pytest.mark.parametrize("elapsed", [10.0, 11.0, 100.0])
def test_deadline_fails_even_without_result(elapsed):
    sim = simulator()
    execution = sim.active_transitions[0].id
    assert not sim.advance_external(execution, elapsed)
    assert sim.marking["Energy"] == 80 and sim.marking["Failed"] == 1
    assert not sim.active_transitions and sim.resource_reservations()["Energy"] == 0
    assert not sim.complete_external(execution, succeeded=True)


@pytest.mark.parametrize("rollback", [False, True])
def test_inhibitor_ends_execution_and_late_result_is_ignored(rollback):
    sim = simulator(rollback_on_inhibition=rollback)
    execution = sim.active_transitions[0].id
    sim.marking["Stop"] = 1
    sim.step()
    assert not sim.active_transitions and sim.marking["Ready"] == int(rollback)
    assert sim.marking["Failed"] == int(not rollback)
    assert not sim.complete_external(execution, succeeded=True)


def test_resource_violation_is_atomic_across_resources():
    sim = simulator(
        resource_rates={"Energy": -2, "Heat": 1},
        resource_limits={"Energy": (0, 100), "Heat": (0, 100)},
    )
    execution = sim.active_transitions[0].id
    sim.marking["Heat"] = 100
    assert not sim.advance_external(execution, 1)
    assert sim.marking["Energy"] == 100 and sim.marking["Heat"] == 100
    assert sim.marking["Failed"] == 1 and sim.marking["_resource_error"] == 1


def test_mission_cancel_does_not_overwrite_original_failure():
    sim = simulator()
    execution = sim.active_transitions[0].id
    sim.cancel_external(execution, failure_outputs=False)
    assert sim.marking["Failed"] == 0 and sim.marking["Arrived"] == 0
    assert sim.resource_reservations()["Energy"] == 0


@pytest.mark.parametrize("elapsed", [math.nan, math.inf, -1])
def test_invalid_clock_observation_rejected(elapsed):
    sim = simulator()
    with pytest.raises(ValueError):
        sim.advance_external(sim.active_transitions[0].id, elapsed)
    assert sim.marking["Energy"] == 100


def test_clock_cannot_go_backwards():
    sim = simulator()
    execution = sim.active_transitions[0].id
    sim.advance_external(execution, 2)
    with pytest.raises(ValueError):
        sim.advance_external(execution, 1)


@pytest.mark.parametrize("duration", [0, -1, math.inf, math.nan])
def test_external_requires_finite_positive_bound(duration):
    with pytest.raises(ValueError):
        simulator(duration=duration)


def test_yaml_loads_external_mode_without_changing_timed_default(tmp_path):
    path = tmp_path / "model.yaml"
    path.write_text(
        yaml.safe_dump(
            dict(
                marking={"Ready": 1},
                transitions=[
                    dict(
                        name="Go",
                        input_arcs={"Ready": 1},
                        output_arcs={"Done": 1},
                        duration=5,
                        completion_mode="external",
                    )
                ],
            )
        )
    )
    sim = build_simulator_from_yaml(path)
    sim.step()
    assert sim.active_transitions[0].completion_mode == "external"
    assert Transition("Ordinary", {}, {}).completion_mode == "timed"


def test_trace_keeps_logical_timestamps_separate_from_observed_duration():
    sim = simulator()
    execution = sim.active_transitions[0].id
    for _ in range(50):
        sim.step()
    sim.advance_external(execution, 2)
    sim.complete_external(execution, succeeded=True)
    entry = next(
        e for e in sim.get_trace_dict()["transition_execution_log"] if e["id"] == execution
    )
    assert entry["end_time"] == sim.time
    assert entry["observed_elapsed"] == 2 and entry["duration_bound"] == 10
    assert entry["trace_clock"] == "simulator"
