from rapn.engine import RAPNSimulator
from rapn.model import Transition


def test_failed_firing_adds_failure_token_without_consuming_input():

    t = Transition(
        name="work",
        duration=1.0,
        input_arcs={"idle": 1},
        output_arcs={"done": 1},
        fire_probability=0.0,
        fire_failure_output_arcs={"failed": 1},
    )

    sim = RAPNSimulator(
        marking={"idle": 1, "done": 0, "failed": 0},
        transitions={"work": t},
        delta_t=1.0,
        rng_seed=1,
    )

    sim.step()

    assert sim.marking["idle"] == 1
    assert sim.marking["done"] == 0
    assert sim.marking["failed"] == 1
