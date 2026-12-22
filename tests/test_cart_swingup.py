"""Validate complete swing-up and ongoing closed-loop balance in the RAPN model."""

import math
from pathlib import Path

import pytest
import yaml

from rapn.pygame.adapter import RAPNPygameAdapter
from rapn.pygame.config import load_scene_config

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "examples/pygame/03_inverted_single_pendulum_supervisor"


def run_steps(adapter, seconds):
    rows = []
    for _ in range(round(seconds / adapter.marking["dt"])):
        adapter.step()
        rows.append((adapter.time, adapter.marking))
    return rows


def settled(m):
    return (
        abs(m["theta"]) <= 0.002
        and abs(m["omega"]) <= 0.005
        and abs(m["cart_position"]) <= 0.005
        and abs(m["cart_velocity"]) <= 0.005
    )


@pytest.mark.parametrize("angle_offset", [-0.1, -0.05, 0, 0.05, 0.1])
@pytest.mark.parametrize("dt", [0.01, 0.02])
def test_swing_up_from_below_and_remain_balanced(tmp_path, angle_offset, dt):
    data = yaml.safe_load((BASE / "cart-swingup.yaml").read_text())
    data["marking"].update(theta=math.pi + angle_offset, dt=dt)
    data["delta_t"] = dt
    for transition in data["transitions"]:
        transition["duration"] = dt
    path = tmp_path / "model.yaml"
    path.write_text(yaml.safe_dump(data))
    adapter = RAPNPygameAdapter(path)
    rows = run_steps(adapter, 25)
    assert adapter.marking["Balanced"] == 1
    assert not adapter.terminated
    assert adapter.time == pytest.approx(25)
    assert any(m["balance_mode"] == 0 for _, m in rows)
    assert any(m["balance_mode"] == 1 for _, m in rows)
    first_balanced = next(t for t, m in rows if m["Balanced"])
    assert first_balanced < 20
    for t, m in rows:
        assert all(math.isfinite(float(v)) for v in m.values())
        assert abs(m["cart_position"]) < 2
        assert abs(m["acceleration"]) <= 15
        assert not m["Failed"]
        if m["Balanced"] or t >= first_balanced - 3 + dt:
            assert settled(m)


def test_control_continues_after_balanced_and_recovers_from_perturbation():
    scene = load_scene_config(BASE / "scene.yaml")
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    run_steps(adapter, 60)
    assert adapter.marking["Balanced"] == 1
    assert not adapter.terminated
    adapter.set_marking_value("theta", 0.05)
    adapter.step()
    assert adapter.marking["Balanced"] == 0
    assert abs(adapter.marking["acceleration"]) > 0
    run_steps(adapter, 20)
    assert adapter.marking["Balanced"] == 1
    assert settled(adapter.marking)
    assert adapter.time > 80
    adapter.reset()
    assert adapter.marking["theta"] == math.pi
    assert adapter.marking["omega"] == 0
    assert adapter.marking["Balanced"] == 0


def test_disabled_swingup_does_not_report_success():
    adapter = RAPNPygameAdapter(
        BASE / "cart-swingup.yaml",
        simulation={"marking_overrides": {"swing_gain": 0, "kick_acceleration": 0}},
    )
    run_steps(adapter, 20)
    assert adapter.marking["Balanced"] == 0
    assert adapter.marking["balance_mode"] == 0


def test_rail_limit_reports_failure_without_clamping_position():
    adapter = RAPNPygameAdapter(
        BASE / "cart-swingup.yaml", simulation={"marking_overrides": {"cart_position": 2.1}}
    )
    run_steps(adapter, 0.1)
    assert adapter.marking["Failed"] == 1
    assert adapter.marking["Balanced"] == 0
    assert adapter.marking["cart_position"] == 2.1


@pytest.mark.parametrize("key", ["j", "l"])
def test_push_control_disturbs_dynamics_and_recovers(key):
    scene = load_scene_config(BASE / "scene.yaml")
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    run_steps(adapter, 25)
    before = adapter.marking.copy()
    control = next(c for c in scene.controls if c["key"] == key)
    adapter.apply_control(control)
    assert adapter.marking["cart_position"] == before["cart_position"]
    assert adapter.marking["theta"] == before["theta"]
    adapter.step()
    m = adapter.marking
    assert m["acceleration"] - m["control_acceleration"] == pytest.approx(
        control["value"] * m["push_strength"]
    )
    assert m["omega"] != before["omega"]
    assert m["cart_velocity"] != before["cart_velocity"]
    assert not m["Balanced"]
    rows = run_steps(adapter, 25)
    assert all(not m["Failed"] for _, m in rows)
    assert adapter.marking["Balanced"]
    assert settled(adapter.marking)


@pytest.mark.parametrize("target", [-0.8, 0.8])
def test_cart_tracks_a_new_target(target):
    scene = load_scene_config(BASE / "scene.yaml")
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    run_steps(adapter, 25)
    adapter.set_marking_value("cart_target", target)
    rows = run_steps(adapter, 25)
    assert all(not m["Failed"] for _, m in rows)
    assert adapter.marking["Balanced"]
    assert abs(adapter.marking["cart_position"] - target) < 0.005
    assert abs(adapter.marking["theta"]) < 0.002
