from __future__ import annotations

from rapn.io.yaml_loader import build_simulator_from_yaml


def test_simple_yaml_loads(simple_model_path):
    sim = build_simulator_from_yaml(simple_model_path)

    assert sim is not None
    assert hasattr(sim, "marking")
    assert "A" in sim.marking
    assert "B" in sim.marking
