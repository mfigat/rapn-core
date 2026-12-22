"""Exercise nonlinear double-pendulum balance through the actual RAPN runner."""

import math
from pathlib import Path

import pytest
import yaml

from rapn.pygame.adapter import RAPNPygameAdapter
from rapn.pygame.config import load_scene_config

BASE = (
    Path(__file__).resolve().parents[1] / "examples/pygame/04_inverted_double_pendulum_supervisor"
)


def advance(adapter, seconds):
    for _ in range(round(seconds / adapter.marking["dt"])):
        adapter.step()
        m = adapter.marking
        assert not m["Failed"]
        assert abs(m["cart_position"]) < 2
        assert all(math.isfinite(float(v)) for v in m.values())
    assert adapter.marking["time_used"] > 0


@pytest.mark.parametrize("angles", [(0.08, -0.05), (-0.08, 0.05), (0.1, 0.1), (-0.1, -0.1)])
@pytest.mark.parametrize("dt", [0.005, 0.0025])
def test_local_balance_and_continued_control(tmp_path, angles, dt):
    data = yaml.safe_load((BASE / "double-balance.yaml").read_text())
    data["marking"].update(theta1=angles[0], theta2=angles[1], dt=dt)
    data["delta_t"] = dt
    for t in data["transitions"]:
        t["duration"] = dt
    p = tmp_path / "model.yaml"
    p.write_text(yaml.safe_dump(data, sort_keys=False))
    adapter = RAPNPygameAdapter(p)
    advance(adapter, 20)
    assert adapter.marking["Balanced"]
    advance(adapter, 5)
    assert adapter.marking["Balanced"]
    assert not adapter.terminated
    for angle in ["theta1", "theta2"]:
        assert abs(adapter.marking[angle]) < 0.002


@pytest.mark.parametrize("key", ["j", "l"])
def test_recovers_from_scene_push_and_target_change(key):
    scene = load_scene_config(BASE / "scene-balance.yaml")
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    advance(adapter, 20)
    assert adapter.marking["Balanced"]
    adapter.apply_control(next(c for c in scene.controls if c["key"] == key))
    advance(adapter, 0.1)
    assert not adapter.marking["Balanced"]
    advance(adapter, 20)
    assert adapter.marking["Balanced"]
    adapter.set_marking_value("cart_target", 0.5 if key == "l" else -0.5)
    advance(adapter, 20)
    assert adapter.marking["Balanced"]
    assert abs(adapter.marking["cart_position"] - adapter.marking["cart_target"]) < 0.005


def test_first_step_satisfies_coupled_equations():
    adapter = RAPNPygameAdapter(BASE / "double-balance.yaml")
    old = adapter.marking.copy()
    adapter.step()
    m = adapter.marking
    c = math.cos(old["theta1"] - old["theta2"])
    s = math.sin(old["theta1"] - old["theta2"])
    a1 = (m["omega1"] - old["omega1"]) / old["dt"]
    a2 = (m["omega2"] - old["omega2"]) / old["dt"]
    assert 2 * a1 + c * a2 == pytest.approx(
        2 * old["g"] * math.sin(old["theta1"])
        - s * old["omega2"] ** 2
        - 2 * m["acceleration"] * math.cos(old["theta1"])
        - old["damping"] * old["omega1"]
    )
    assert c * a1 + a2 == pytest.approx(
        old["g"] * math.sin(old["theta2"])
        + s * old["omega1"] ** 2
        - m["acceleration"] * math.cos(old["theta2"])
        - old["damping"] * old["omega2"]
    )
