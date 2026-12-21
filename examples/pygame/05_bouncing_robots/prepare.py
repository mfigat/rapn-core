"""Instantiate one reusable robot subnet several times in one RAPN model."""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

import yaml


def robot(index, rng):
    prefix = f"r{index}"
    speed, heading = rng.uniform(30, 90), rng.uniform(-math.pi, math.pi)
    x, y, vx, vy, token = (f"{prefix}_{key}" for key in ("x", "y", "vx", "vy", "moving"))
    marking = {
        x: rng.uniform(80, 650),
        y: rng.uniform(80, 540),
        vx: speed * math.cos(heading),
        vy: speed * math.sin(heading),
        token: 1,
    }
    transition = dict(
        name=f"Move_{prefix}",
        duration=0.05,
        input_arcs={token: 1},
        output_arcs={token: 1},
        action_updates={
            x: f"clamp({x} + {vx} * 0.05, 50, 700)",
            y: f"clamp({y} + {vy} * 0.05, 50, 580)",
            vx: f"-{vx} if {x} <= 50 or {x} >= 700 else {vx}",
            vy: f"-{vy} if {y} <= 50 or {y} >= 580 else {vy}",
        },
    )
    obj = dict(
        id=prefix,
        type="robot",
        x=x,
        y=y,
        radius=14,
        label=prefix,
        color=["blue", "green", "orange", "red", "yellow"][index % 5],
    )
    return marking, transition, obj


def prepare(output, count=5, seed=42):
    if not 1 <= count <= 20:
        raise ValueError("Choose between 1 and 20 robots")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    rng = random.Random(seed)
    model = dict(delta_t=0.05, selection_policy="priority", marking={}, transitions=[])
    scene = dict(
        model="net.yaml",
        window=dict(width=1280, height=820, fps=30, title="One robot subnet, multiple instances"),
        simulation=dict(auto_start=False, steps_per_second=20, max_steps=2000),
        layout=dict(right_panel_width=470),
        world=dict(background=[25, 26, 30]),
        panels=dict(show_marking=True, show_controls=True, show_timeline=True, show_chart=True),
        hud=dict(places=["r1_x", "r1_y", "r1_vx", "r1_vy"]),
        chart=dict(series=["r1_x", "r1_y"], height=200, max_points=500),
        timeline=dict(height=180, max_points=500),
        objects=[],
    )
    for i in range(1, count + 1):
        marking, t, obj = robot(i, rng)
        model["marking"].update(marking)
        model["transitions"].append(t)
        scene["objects"].append(obj)
    scene["objects"].insert(
        0, dict(id="bounds", type="rect", x=375, y=315, width=650, height=530, color=[45, 55, 65])
    )
    for name, obj in [("net.yaml", model), ("scene.yaml", scene)]:
        (output / name).write_text(yaml.safe_dump(obj, sort_keys=False))
    print(f"Created {count} robot subnets in {output}/net.yaml and scene.yaml (seed {seed})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    prepare(args.output, args.count, args.seed)
