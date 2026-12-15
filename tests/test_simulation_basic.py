from __future__ import annotations

import yaml

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation


def test_simulation_runs_without_crashing(simple_model_path):
    sim = build_simulator_from_yaml(simple_model_path)

    run_simulation(sim, steps=5)

    assert sim.step_index >= 0
    assert hasattr(sim, "marking")


def test_simple_model_reaches_done(simple_model_path):
    sim = build_simulator_from_yaml(simple_model_path)

    run_simulation(sim, steps=5)

    assert sim.marking.get("Done", 0) >= 1


def test_enabled_check_accepts_a_consuming_resource_transition(tmp_path):
    model_path = tmp_path / "resource_consumption.yaml"
    model_path.write_text(
        yaml.safe_dump(
            {
                "delta_t": 0.1,
                "resource_places": ["Energy"],
                "marking": {"Ready": 1, "Done": 0, "Energy": 10.0},
                "transitions": [
                    {
                        "name": "ConsumeEnergy",
                        "duration": 1.0,
                        "input_arcs": {"Ready": 1},
                        "output_arcs": {"Done": 1},
                        "resource_rates": {"Energy": -2.0},
                        "resource_limits": {"Energy": [0.0, 10.0]},
                    }
                ],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    sim = build_simulator_from_yaml(model_path)

    sim.check_enabled_for_next_step()

    assert sim.enabled_transitions == ["ConsumeEnergy"]


def test_enabled_check_rejects_production_above_resource_upper_limit(tmp_path):
    model_path = tmp_path / "resource_production.yaml"
    model_path.write_text(
        yaml.safe_dump(
            {
                "delta_t": 0.1,
                "resource_places": ["Energy"],
                "marking": {"Ready": 1, "Done": 0, "Energy": 9.0},
                "transitions": [
                    {
                        "name": "ProduceEnergy",
                        "duration": 1.0,
                        "input_arcs": {"Ready": 1},
                        "output_arcs": {"Done": 1},
                        "resource_rates": {"Energy": 2.0},
                        "resource_limits": {"Energy": [0.0, 10.0]},
                    }
                ],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    sim = build_simulator_from_yaml(model_path)

    sim.check_enabled_for_next_step()

    assert sim.enabled_transitions == []
