"""New reservations must preserve bounds of executions already in progress."""

import pytest

from rapn.core.timed_petri_net import RAPNSimulator, Transition


@pytest.mark.parametrize("record_trace", [False, True])
@pytest.mark.parametrize("rate", [-1.0, 1.0])
@pytest.mark.parametrize("delayed", [False, True])
def test_competitor_waits_for_protected_execution_then_resumes(rate, delayed, record_trace):
    # The long action ends exactly at 100. A competing one-unit reservation
    # fits its own limits, but would interrupt the long action if admitted.
    main = Transition(
        "main",
        {"ready": 1},
        {"done": 1},
        duration=5,
        resource_rates={"energy": rate},
        resource_limits={"energy": (100, 200) if rate < 0 else (0, 100)},
        priority=10,
    )
    competitor = Transition(
        "competitor",
        {"other_ready": 2},
        {"other_done": 1},
        duration=1,
        resource_rates={"energy": rate},
        resource_limits={"energy": (0, 200)},
    )
    sim = RAPNSimulator(
        marking={"ready": 1, "other_ready": 0 if delayed else 2, "energy": 100 - rate * 5},
        transitions={t.name: t for t in [main, competitor]},
        delta_t=0.1,
        record_trace=record_trace,
        selection_policy="priority",
    )
    sim.step()
    if delayed:
        sim.marking["other_ready"] = 2
    for _ in range(49):
        sim.step()
        assert sim.marking["other_ready"] == 2
        assert sim.marking["_resource_error"] == 0
    assert sim.marking["done"] == 1
    assert sim.marking["energy"] == pytest.approx(100)
    for _ in range(11):
        sim.step()
    assert sim.marking["other_done"] == 1
    assert sim.marking["energy"] == pytest.approx(100 + rate)
    assert sim.marking["_resource_error"] == 0


@pytest.mark.parametrize("shared_resource", [False, True])
def test_safe_concurrent_execution_is_still_allowed(shared_resource):
    main = Transition(
        "main",
        {"ready": 1},
        {"done": 1},
        duration=5,
        resource_rates={"energy": -1},
        resource_limits={"energy": (100, 200)},
        priority=10,
    )
    resource = "energy" if shared_resource else "other_energy"
    competitor = Transition(
        "competitor",
        {"other_ready": 1},
        {"other_done": 1},
        duration=1,
        resource_rates={resource: -1},
        resource_limits={resource: (0, 200)},
    )
    sim = RAPNSimulator(
        marking={"ready": 1, "other_ready": 1, "energy": 106, "other_energy": 1},
        transitions={t.name: t for t in [main, competitor]},
        delta_t=0.1,
        selection_policy="priority",
    )
    sim.step()
    assert {t.name for t in sim.active_transitions} == {"main", "competitor"}
    for _ in range(49):
        sim.step()
    assert sim.marking["done"] == sim.marking["other_done"] == 1
    assert sim.marking["_resource_error"] == 0
    assert sim.marking["energy"] == pytest.approx(100 if shared_resource else 101)
