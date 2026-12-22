"""Behavioral checks for the T6 rover and cart exercises."""

import importlib.util
import math
from pathlib import Path

import pytest

from rapn.pygame.adapter import RAPNPygameAdapter

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "examples/pygame/03_inverted_single_pendulum_supervisor"


def load_generator():
    path = ROOT / "examples/mission_lab/prepare.py"
    spec = importlib.util.spec_from_file_location("mission_scene_test", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("angle", [i * 0.05 for i in range(-6, 7)])
def test_cart_balances_across_selectable_initial_angles(angle):
    adapter = RAPNPygameAdapter(
        BASE / "cart-balance.yaml", simulation={"marking_overrides": {"theta": angle}}
    )
    rows = []
    for _ in range(1300):
        adapter.step()
        rows.append((adapter.time, adapter.marking))
        if adapter.terminated:
            break
    assert adapter.marking["Done"] == 1
    assert adapter.marking["Failed"] == 0
    assert adapter.time < 10
    for t, m in rows:
        assert abs(m["cart_position"]) < 2
        assert abs(m["acceleration"]) <= 15
        assert all(math.isfinite(float(v)) for v in m.values())
        if t >= adapter.time - 2:
            assert abs(m["theta"]) <= 0.02
            assert abs(m["omega"]) <= 0.05
            assert abs(m["cart_position"]) <= 0.05
            assert abs(m["cart_velocity"]) <= 0.05


def test_cart_reports_failure_outside_balance_range():
    adapter = RAPNPygameAdapter(
        BASE / "cart-balance.yaml", simulation={"marking_overrides": {"theta": 1.3}}
    )
    for _ in range(5):
        adapter.step()
    assert adapter.marking["Failed"] == 1
    assert adapter.marking["Done"] == 0


def test_rover_moves_without_teleports_and_reset_restores_base(tmp_path):
    from rapn.pygame.config import load_scene_config
    from rapn.pygame.renderer import motion_object

    load_generator().prepare(tmp_path / "mission")
    scene = load_scene_config(tmp_path / "mission/scene.yaml")
    (rover,) = [o for o in scene.objects if o["type"] == "robot"]
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    positions = [motion_object(rover, adapter.execution_log, adapter.time)["x"]]
    for _ in range(6000):
        adapter.step()
        adapter.trim_execution_log(1000, since=max(0, adapter.time - 60))
        positions.append(motion_object(rover, adapter.execution_log, adapter.time)["x"])
        if adapter.terminated:
            break
    assert min(positions) == 130
    assert max(positions) == pytest.approx(460)
    assert max(abs(b - a) for a, b in zip(positions, positions[1:], strict=False)) < 2
    assert any(b > a for a, b in zip(positions, positions[1:], strict=False))
    assert any(b < a for a, b in zip(positions, positions[1:], strict=False))
    assert adapter.marking["Delivered"] >= 1
    adapter.reset()
    assert motion_object(rover, adapter.execution_log, adapter.time)["x"] == 130


def test_motion_freezes_on_early_failure_and_uses_recorded_duration():
    from rapn.pygame.renderer import motion_object

    obj = dict(x=0, y=0, transition_motion={"Drive": {"from": [0, 0], "to": [100, 0]}})
    entry = dict(event_type="transition", name="Drive", start_time=0, end_time=None, duration=10)
    assert motion_object(obj, [entry], 5)["x"] == 50
    entry.update(end_time=3, status="failed")
    assert motion_object(obj, [entry], 8)["x"] == 30
    assert obj["x"] == 0


def test_pendulum_up_down_and_reset_instructions():
    from rapn.client.pygame_cli import _apply_param_delta
    from rapn.pygame.config import load_scene_config

    scene = load_scene_config(BASE / "scene-study.yaml")
    param = next(p for p in scene.raw["parameter_controls"]["select"] if p["place"] == "swing_gain")
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    _apply_param_delta(adapter, param, 1)
    assert adapter.marking["swing_gain"] == 0.5
    _apply_param_delta(adapter, param, -1)
    assert adapter.marking["swing_gain"] == 0
    _apply_param_delta(adapter, param, 1)
    for _ in range(2100):
        adapter.step()
        if adapter.terminated:
            break
    assert adapter.marking["Done"] == 1
    adapter.reset()
    assert adapter.marking["swing_gain"] == 0
