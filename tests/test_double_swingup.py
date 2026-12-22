"""Validate the complete hanging-start experiment through RAPN."""

import math
from pathlib import Path

import pytest
import yaml

from rapn.pygame.adapter import RAPNPygameAdapter
from rapn.pygame.config import load_scene_config

BASE = (
    Path(__file__).resolve().parents[1] / "examples/pygame/04_inverted_double_pendulum_supervisor"
)


@pytest.mark.parametrize("dt", [0.005, 0.0025])
def test_hanging_start_reaches_upright_and_keeps_balancing(tmp_path, dt):
    data = yaml.safe_load((BASE / "double-swingup.yaml").read_text())
    assert data["marking"]["theta1"] == math.pi
    assert data["marking"]["theta2"] == math.pi
    assert data["marking"]["omega1"] == data["marking"]["omega2"] == 0
    data["marking"]["dt"] = data["delta_t"] = dt
    for t in data["transitions"]:
        t["duration"] = dt
    model = tmp_path / "swingup.yaml"
    model.write_text(yaml.safe_dump(data, sort_keys=False))
    a = RAPNPygameAdapter(model)
    seen_swing = seen_balance = False
    for _ in range(round(25 / dt)):
        a.step()
        m = a.marking
        assert not m["Failed"]
        assert abs(m["cart_position"]) < 2
        assert abs(m["control_acceleration"]) <= 15
        assert all(math.isfinite(float(v)) for v in m.values())
        seen_swing |= m["balance_mode"] == 0
        seen_balance |= m["balance_mode"] == 1
    assert seen_swing and seen_balance
    assert a.marking["Balanced"]
    assert not a.terminated
    assert a.time == pytest.approx(25)
    for key in ["theta1", "theta2"]:
        assert abs(a.marking[key]) < 0.002
    a.reset()
    assert a.marking["theta1"] == a.marking["theta2"] == math.pi


def test_stronger_push_uses_selected_strength_without_teleporting():
    scene = load_scene_config(BASE / "scene-swingup.yaml")
    a = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    a.set_marking_value("push_strength", 12)
    before = a.marking.copy()
    a.apply_control(next(c for c in scene.controls if c["key"] == "j"))
    assert a.marking["cart_position"] == before["cart_position"]
    assert a.marking["theta1"] == before["theta1"]
    a.step()
    assert a.marking["acceleration"] - a.marking["control_acceleration"] == pytest.approx(-12)
    assert a.marking["push_direction"] == 0
    assert -12 < a.marking["push_acceleration"] < 0


def test_unsuccessful_capture_reports_failure():
    a = RAPNPygameAdapter(
        BASE / "double-swingup.yaml",
        simulation={"marking_overrides": {"time_used": 8, "theta1": 1.0, "theta2": 1.0}},
    )
    a.step()
    assert a.marking["Failed"]
    assert not a.marking["Balanced"]
