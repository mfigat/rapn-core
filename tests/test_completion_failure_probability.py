import pytest

from rapn.engine import RAPNSimulator
from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.model import Transition


class CountingRandom:
    def __init__(self, value: float):
        self.value = value
        self.calls = 0

    def random(self) -> float:
        self.calls += 1
        return self.value


def test_completion_failure_probability_is_complement_of_completion_probability():
    transition = Transition(
        name="drive",
        duration=1.0,
        input_arcs={"idle": 1},
        output_arcs={"done": 1},
        completion_failure_probability=0.25,
    )

    assert transition.completion_failure_probability == 0.25
    assert transition.completion_probability == 0.75


def test_completion_failure_probability_from_marking_produces_failure_output(tmp_path):
    model = tmp_path / "model.yaml"
    model.write_text(
        """
delta_t: 1.0
marking:
  idle: 1
  done: 0
  failed: 0
  drive_failure_probability: 0.25
transitions:
  - name: drive
    duration: 1.0
    input_arcs: {idle: 1}
    output_arcs: {done: 1}
    completion_failure_probability: drive_failure_probability
    completion_failure_output_arcs: {failed: 1}
"""
    )

    simulator = build_simulator_from_yaml(
        model,
        marking_overrides={"drive_failure_probability": 1.0},
        rng_seed=1,
    )
    simulator.step()

    assert simulator.transitions["drive"].completion_failure_probability == 1.0
    assert simulator.transitions["drive"].completion_probability == 0.0
    assert simulator.marking["done"] == 0
    assert simulator.marking["failed"] == 1


def test_exactly_one_probability_draw_occurs_when_transition_completes():
    transition = Transition(
        name="drive",
        duration=2.0,
        input_arcs={"idle": 1},
        output_arcs={"done": 1},
        completion_failure_output_arcs={"failed": 1},
        completion_failure_probability=0.5,
    )
    simulator = RAPNSimulator(
        marking={"idle": 1, "done": 0, "failed": 0},
        transitions={"drive": transition},
        delta_t=1.0,
        rng_seed=1,
    )

    simulator.step()
    completion_rng = CountingRandom(0.75)
    simulator._rng = completion_rng
    simulator.step()

    assert completion_rng.calls == 1
    assert simulator.marking["done"] == 0
    assert simulator.marking["failed"] == 1


def test_probability_forms_are_mutually_exclusive_in_yaml(tmp_path):
    model = tmp_path / "model.yaml"
    model.write_text(
        """
marking: {idle: 1}
transitions:
  - name: drive
    input_arcs: {idle: 1}
    completion_probability: 0.9
    completion_failure_probability: 0.1
"""
    )

    with pytest.raises(
        ValueError, match="both completion_probability and completion_failure_probability"
    ):
        build_simulator_from_yaml(model)


def test_probability_forms_are_mutually_exclusive_for_direct_model():
    with pytest.raises(
        ValueError, match="either completion_probability or completion_failure_probability"
    ):
        Transition(
            name="drive",
            duration=1.0,
            input_arcs={},
            output_arcs={},
            completion_probability=0.9,
            completion_failure_probability=0.1,
        )


@pytest.mark.parametrize("probability", [-0.01, 1.01])
def test_completion_failure_probability_must_be_in_unit_interval(probability):
    with pytest.raises(ValueError, match="completion_failure_probability must be in"):
        Transition(
            name="drive",
            duration=1.0,
            input_arcs={},
            output_arcs={},
            completion_failure_probability=probability,
        )


def test_existing_completion_probability_remains_unchanged():
    transition = Transition(
        name="legacy",
        duration=1.0,
        input_arcs={},
        output_arcs={},
        completion_probability=0.8,
    )

    assert transition.completion_failure_probability is None
    assert transition.completion_probability == 0.8


def test_zero_completion_probability_never_succeeds_at_rng_lower_boundary():
    transition = Transition(
        name="drive",
        duration=1.0,
        input_arcs={"idle": 1},
        output_arcs={"done": 1},
        completion_failure_output_arcs={"failed": 1},
        completion_failure_probability=1.0,
    )
    simulator = RAPNSimulator(
        marking={"idle": 1, "done": 0, "failed": 0},
        transitions={"drive": transition},
        delta_t=1.0,
        rng_seed=1,
    )
    simulator.step()
    simulator._rng = CountingRandom(0.0)
    simulator.step()

    assert simulator.marking["done"] == 0
    assert simulator.marking["failed"] == 1
