"""Exercise swing-up feedback, actual disturbances and the wider rail in RAPN."""

import math
from pathlib import Path

import pytest
import yaml

from rapn.pygame.adapter import RAPNPygameAdapter
from rapn.pygame.config import load_scene_config

BASE = (
    Path(__file__).resolve().parents[1] / "examples/pygame/04_inverted_double_pendulum_supervisor"
)


def adapter_at_dt(tmp_path, dt, **overrides):
    data = yaml.safe_load((BASE / "double-feedback.yaml").read_text())
    data["marking"].update(dt=dt, **overrides)
    data["delta_t"] = dt
    for transition in data["transitions"]:
        transition["duration"] = dt
    path = tmp_path / "feedback.yaml"
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    return RAPNPygameAdapter(path)


def advance(adapter, seconds):
    for _ in range(round(seconds / adapter.marking["dt"])):
        adapter.step()
        m = adapter.marking
        assert not m["Failed"]
        assert abs(m["cart_position"]) < m["rail_limit"]
        assert abs(m["control_acceleration"]) <= 15
        assert all(math.isfinite(float(v)) for v in m.values())


@pytest.mark.parametrize("dt", [0.005, 0.0025])
@pytest.mark.parametrize("push_time", [1, 3, 5, 7])
@pytest.mark.parametrize("direction", [-1, 1])
def test_push_during_swingup_then_balance(tmp_path, dt, push_time, direction):
    adapter = adapter_at_dt(tmp_path, dt)
    advance(adapter, push_time)
    assert adapter.marking["balance_mode"] == 0
    before = adapter.marking.copy()
    adapter.set_marking_value("push_direction", direction)
    advance(adapter, dt)
    assert adapter.marking["acceleration"] - adapter.marking[
        "control_acceleration"
    ] == pytest.approx(direction * 4)
    assert adapter.marking["cart_velocity"] - before["cart_velocity"] == pytest.approx(
        adapter.marking["acceleration"] * dt
    )
    advance(adapter, 25 - push_time - dt)
    assert adapter.marking["Balanced"]
    assert adapter.marking["balance_mode"] == 1
    assert not adapter.terminated
    adapter.reset()
    assert adapter.marking["theta1"] == adapter.marking["theta2"] == math.pi


@pytest.mark.parametrize("offset", [-0.1, 0.1])
def test_initial_angle_deviations(tmp_path, offset):
    adapter = adapter_at_dt(tmp_path, 0.005, theta1=math.pi + offset, theta2=math.pi - offset)
    advance(adapter, 25)
    assert adapter.marking["Balanced"]


def test_feedback_changes_input_without_replaying_physical_state(tmp_path):
    adapter = adapter_at_dt(tmp_path, 0.005, theta1=math.pi + 0.05)
    old = adapter.marking.copy()
    adapter.step()
    m = adapter.marking
    assert abs(m["feedback_correction"]) > 0.01
    assert m["control_acceleration"] != pytest.approx(m["nominal_acceleration"])
    assert m["theta1"] != pytest.approx(m["ref_theta1"])
    c = math.cos(old["theta1"] - old["theta2"])
    s = math.sin(old["theta1"] - old["theta2"])
    a1 = (m["omega1"] - old["omega1"]) / old["dt"]
    a2 = (m["omega2"] - old["omega2"]) / old["dt"]
    assert 2 * a1 + c * a2 == pytest.approx(
        19.62 * math.sin(old["theta1"])
        - s * old["omega2"] ** 2
        - 2 * m["acceleration"] * math.cos(old["theta1"])
        - 0.08 * old["omega1"]
    )
    assert c * a1 + a2 == pytest.approx(
        9.81 * math.sin(old["theta2"])
        + s * old["omega1"] ** 2
        - m["acceleration"] * math.cos(old["theta2"])
        - 0.08 * old["omega2"]
    )


def test_same_push_fails_without_swingup_feedback(tmp_path):
    adapter = adapter_at_dt(tmp_path, 0.005, feedback_enabled=0)
    advance(adapter, 3)
    adapter.set_marking_value("push_direction", 1)
    for _ in range(1200):
        adapter.step()
        if adapter.marking["Failed"]:
            break
    assert adapter.marking["Failed"]
    assert not adapter.marking["Balanced"]


@pytest.mark.parametrize(
    "model", ["double-balance.yaml", "double-swingup.yaml", "double-feedback.yaml"]
)
@pytest.mark.parametrize("position", [-4.01, 4.01])
def test_expanded_rail_still_stops_at_boundary(model, position):
    adapter = RAPNPygameAdapter(
        BASE / model, simulation={"marking_overrides": {"cart_position": position}}
    )
    assert adapter.marking["rail_limit"] == 4
    adapter.step()
    assert adapter.marking["Failed"]
    assert not adapter.marking["Balanced"]


@pytest.mark.parametrize("name", ["balance", "swingup", "feedback"])
def test_three_meters_is_inside_the_rail_and_visible(name):
    scene = load_scene_config(BASE / f"scene-{name}.yaml")
    adapter = RAPNPygameAdapter(scene.model, simulation={"marking_overrides": {"cart_position": 3}})
    adapter.step()
    assert not adapter.marking["Failed"]
    track = next(o for o in scene.objects if o["id"] == "track")
    assert track["x1"] < adapter.marking["pivot_x"] < track["x2"]


@pytest.mark.parametrize("direction", [-1, 1])
def test_strong_push_after_stabilization_recovers(tmp_path, direction):
    adapter = adapter_at_dt(tmp_path, 0.005)
    advance(adapter, 20)
    assert adapter.marking["Balanced"]
    adapter.set_marking_value("push_strength", 20)
    adapter.set_marking_value("push_direction", direction)
    advance(adapter, 0.005)
    assert not adapter.marking["Balanced"]
    peak_angle = 0
    for _ in range(2999):
        advance(adapter, 0.005)
        peak_angle = max(peak_angle, abs(adapter.marking["theta1"]), abs(adapter.marking["theta2"]))
    assert peak_angle > 0.1
    assert adapter.marking["Balanced"]
