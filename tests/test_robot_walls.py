"""Radius-aware wall contacts and configurable robot populations."""

import importlib.util
from pathlib import Path

import pytest
import yaml

from rapn.io.yaml_loader import build_simulator_from_yaml

ROOT = Path(__file__).resolve().parents[1]


def generator():
    spec = importlib.util.spec_from_file_location(
        "robot_generator", ROOT / "examples/pygame/05_bouncing_robots/prepare.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("count", [1, 5, 10, 20])
@pytest.mark.parametrize("radius", [8, 14, 24])
def test_population_and_entire_bodies_remain_in_arena(tmp_path, count, radius):
    generator().prepare(tmp_path / "robots", count, 42, radius)
    scene = yaml.safe_load((tmp_path / "robots/scene.yaml").read_text())
    robots = [o for o in scene["objects"] if o["type"] == "robot"]
    assert len(robots) == count
    assert len(scene["timeline"]["transitions"]) <= 5
    sim = build_simulator_from_yaml(tmp_path / "robots/net.yaml")
    for _ in range(500):
        sim.step()
        for robot in robots:
            x, y = sim.marking[robot["x"]], sim.marking[robot["y"]]
            r = sim.marking[robot["radius"]]
            assert 50 <= x - r and x + r <= 700
            assert 50 <= y - r and y + r <= 580
            bounds = scene["objects"][0]
            assert bounds.get("dy", 0) == robot.get("dy", 0)


@pytest.mark.parametrize(
    "x,y,vx,vy,expected",
    [
        (685, 300, 40, 0, (685, 300, -40, 0)),
        (65, 300, -40, 0, (65, 300, 40, 0)),
        (300, 65, 0, -40, (300, 65, 0, 40)),
        (685, 565, 40, 40, (685, 565, -40, -40)),
        (684, 300, 40, 0, (686, 300, -40, 0)),
        (66, 300, -40, 0, (64, 300, 40, 0)),
        (65, 300, 24940, 0, (68, 300, 24940, 0)),
    ],
)
def test_contact_and_remaining_distance(tmp_path, x, y, vx, vy, expected):
    generator().prepare(tmp_path / "robots", 1)
    sim = build_simulator_from_yaml(tmp_path / "robots/net.yaml")
    sim.marking.update(r1_x=x, r1_y=y, r1_vx=vx, r1_vy=vy)
    sim.step()
    assert tuple(sim.marking[f"r1_{key}"] for key in ("x", "y", "vx", "vy")) == pytest.approx(
        expected
    )


@pytest.mark.parametrize("radius", [0, -1, 265, float("nan"), float("inf")])
def test_invalid_radius_is_rejected_before_writing(tmp_path, radius):
    with pytest.raises(ValueError):
        generator().prepare(tmp_path / "robots", radius=radius)
    assert not (tmp_path / "robots").exists()
