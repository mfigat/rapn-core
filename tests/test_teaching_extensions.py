"""Numerical checks for the bounded tutorial extensions, not physical validation."""

from __future__ import annotations

import importlib.util
import random
from pathlib import Path

import pytest
import yaml

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.pygame.adapter import RAPNPygameAdapter

ROOT = Path(__file__).resolve().parents[1]


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def states(sim, steps=2100):
    sim.check_enabled_for_next_step()
    result = [(sim.time, dict(sim.marking))]
    for _ in range(steps):
        if sim.terminated:
            break
        sim.step()
        result.append((sim.time, dict(sim.marking)))
    return result


def test_robot_instances_move_independently_and_stay_inside_bounds(tmp_path):
    module = load_module(ROOT / "examples/pygame/05_bouncing_robots/prepare.py")
    module.prepare(tmp_path / "robots", 5, 42)
    sim = build_simulator_from_yaml(tmp_path / "robots/net.yaml")
    before = dict(sim.marking)
    sim.step()
    for i in range(1, 6):
        assert sim.marking[f"r{i}_x"] == pytest.approx(
            before[f"r{i}_x"] + 0.05 * before[f"r{i}_vx"]
        )
    for _, marking in states(sim, 1000):
        for i in range(1, 6):
            assert (
                50 + marking[f"r{i}_radius"] <= marking[f"r{i}_x"] <= 700 - marking[f"r{i}_radius"]
            )
            assert (
                50 + marking[f"r{i}_radius"] <= marking[f"r{i}_y"] <= 580 - marking[f"r{i}_radius"]
            )
            assert abs(marking[f"r{i}_vx"]) == pytest.approx(abs(before[f"r{i}_vx"]))
            assert abs(marking[f"r{i}_vy"]) == pytest.approx(abs(before[f"r{i}_vy"]))


@pytest.mark.parametrize("name,success", [("torque-pendulum.yaml", False), ("tuned.yaml", True)])
def test_pendulum_failure_and_selected_controller(name, success):
    path = ROOT / "examples/pygame/03_inverted_single_pendulum_supervisor" / name
    sim = build_simulator_from_yaml(path)
    rows = states(sim)
    assert sim.terminated
    assert sim.marking["Done"] == int(success)
    assert sim.marking["Failed"] == int(not success)
    assert sim.time < 41
    if success:
        stable = [m for t, m in rows if t >= sim.time - 2]
        assert stable and all(abs(m["theta"]) <= 0.05 and abs(m["omega"]) <= 0.1 for m in stable)


@pytest.mark.parametrize(
    "speed,charger,threshold", [(s, c, t) for s in (1, 2) for c in (2, 8) for t in (30, 70)]
)
def test_charger_policy_delivery_and_resource_bounds(tmp_path, speed, charger, threshold):
    module = load_module(ROOT / "scripts/validation/build_interactive_tutorials.py")
    model = module.mission_model(
        100, "quadratic", 0.5, speed, 5, charger=charger, threshold=threshold
    )
    path = tmp_path / "mission.yaml"
    path.write_text(yaml.safe_dump(model))
    random.seed(42)
    sim = build_simulator_from_yaml(path, rng_seed=42)
    rows = states(sim, 2000)
    assert sim.terminated
    assert all(0 <= m["energy"] <= 100 and m["_resource_error"] == 0 for _, m in rows)
    assert (sim.marking["Delivered"] == 5) == (threshold == 70)


def test_same_mission_in_headless_and_pygame_with_same_random_protocol(tmp_path):
    module = load_module(ROOT / "scripts/validation/build_interactive_tutorials.py")
    path = tmp_path / "mission.yaml"
    path.write_text(yaml.safe_dump(module.mission_model(100, samples=5)))
    random.seed(42)
    expected = states(build_simulator_from_yaml(path, rng_seed=42))
    random.seed(42)
    adapter = RAPNPygameAdapter(path, simulation={"rng_seed": 42, "max_steps": 2100})
    actual = [(adapter.time, adapter.marking)]
    for _ in range(2100):
        if adapter.terminated:
            break
        adapter.step()
        actual.append((adapter.time, adapter.marking))
    assert actual == expected
    assert actual[-1][1]["Delivered"] == 2


def test_repeated_scene_does_not_confuse_deliveries_with_current_location(tmp_path):
    from rapn.pygame.renderer import motion_object, truth

    module = load_module(ROOT / "examples/mission_lab/prepare.py")
    module.prepare(tmp_path / "inputs")
    scene = yaml.safe_load((tmp_path / "inputs/scene.yaml").read_text())
    (rover,) = [o for o in scene["objects"] if o["type"] == "robot"]
    marking = dict(Ready=0, AtSample=1, Collected=0, Failed=0, Delivered=2)
    assert truth(marking, rover.get("visible_if"))
    # Previous deliveries must not draw a second rover at the base.
    log = [dict(event_type="transition", name="Drive", start_time=20, end_time=30, duration=10)]
    assert motion_object(rover, log, 31)["x"] == 460
