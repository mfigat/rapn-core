"""Reject invalid clocks and durations before they corrupt a simulation."""

import pytest
import yaml

from rapn import RAPNSimulator, Transition, build_simulator_from_yaml


@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf"), "0.1"])
def test_invalid_time_step_rejected_by_yaml_and_constructor(tmp_path, value):
    with pytest.raises(ValueError, match="delta_t"):
        RAPNSimulator(marking={}, transitions={}, delta_t=value)
    model = tmp_path / "net.yaml"
    model.write_text(yaml.safe_dump({"delta_t": value, "marking": {}, "transitions": []}))
    with pytest.raises(ValueError, match="delta_t"):
        build_simulator_from_yaml(model)


def test_injected_invalid_clock_does_not_change_state():
    sim = RAPNSimulator(marking={"Ready": 1}, transitions={})
    sim.delta_t = -1
    with pytest.raises(ValueError, match="delta_t"):
        sim.step()
    assert sim.time == sim.step_index == 0
    assert sim.marking == sim.initial_marking


@pytest.mark.parametrize("field", ["duration", "sigma"])
@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), "1"])
def test_invalid_transition_timing_rejected_at_construction_and_sampling(field, value):
    with pytest.raises(ValueError, match=field):
        Transition("Work", {}, {}, **{field: value})
    transition = Transition("Work", {}, {}, duration=1)
    setattr(transition, field, value)
    with pytest.raises(ValueError, match=field):
        transition.sample_duration()


def test_unknown_distribution_rejected_even_without_variation():
    with pytest.raises(ValueError, match="Unsupported distribution"):
        Transition("Work", {}, {}, duration=1, distribution="typo")


def test_zero_duration_still_completes():
    transition = Transition("Work", {"Ready": 1}, {"Done": 1}, duration=0)
    sim = RAPNSimulator(marking={"Ready": 1}, transitions={"Work": transition})
    sim.step()
    assert sim.marking["Done"] == 1 and sim.marking["Ready"] == 0
