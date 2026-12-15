import pytest

from rapn.io.yaml_loader import build_simulator_from_yaml


def test_sampled_capacity_propagates_through_order_independent_aliases(tmp_path):
    path = tmp_path / "model.yaml"
    path.write_text("""marking:
  energy_2: capacity_2
  capacity_2: capacity
  energy: capacity
  capacity: 1000
transitions: []
""")
    sim = build_simulator_from_yaml(path, marking_overrides={"capacity": 500})
    for key in ["energy_2", "capacity_2", "energy", "capacity"]:
        assert sim.marking[key] == 500
    sim = build_simulator_from_yaml(path, marking_overrides={"capacity": 500, "energy": 123})
    assert sim.marking["energy"] == 123
    assert sim.marking["energy_2"] == 500


def test_cyclic_marking_reference_is_rejected(tmp_path):
    path = tmp_path / "model.yaml"
    path.write_text("marking: {a: b, b: a}\ntransitions: []\n")
    with pytest.raises(ValueError, match="Cyclic marking reference"):
        build_simulator_from_yaml(path)
