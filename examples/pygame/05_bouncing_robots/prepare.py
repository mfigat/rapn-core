"""Instantiate one reusable robot subnet several times in one RAPN model."""

from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

import yaml

ARENA = dict(arena_left=50, arena_right=700, arena_top=50, arena_bottom=580)
VIEW_Y_OFFSET = 180


def robot(index, rng, radius=14):
    prefix = f"r{index}"
    speed, heading = rng.uniform(30, 90), rng.uniform(-math.pi, math.pi)
    x, y, vx, vy, token = (f"{prefix}_{key}" for key in ("x", "y", "vx", "vy", "moving"))
    marking = {
        x: rng.uniform(ARENA["arena_left"] + radius, ARENA["arena_right"] - radius),
        y: rng.uniform(ARENA["arena_top"] + radius, ARENA["arena_bottom"] - radius),
        f"{prefix}_radius": radius,
        f"{prefix}_heading": heading,
        f"{prefix}_x_phase": 0,
        f"{prefix}_y_phase": 0,
        vx: speed * math.cos(heading),
        vy: speed * math.sin(heading),
        token: 1,
    }
    updates = {}
    for axis, position, velocity, low, high in (
        ("x", x, vx, "arena_left", "arena_right"),
        ("y", y, vy, "arena_top", "arena_bottom"),
    ):
        r = f"{prefix}_radius"
        phase = f"{prefix}_{axis}_phase"
        span = f"({high} - {low} - 2*{r})"
        # Fold the complete step into the radius-inset interval. This also
        # handles corner impacts and multiple crossings in a single step.
        updates[phase] = f"({position} - ({low} + {r}) + {velocity} * dt) % (2*{span})"
        updates[position] = f"{low} + {r} + min({phase}, 2*{span} - {phase})"
        updates[velocity] = (
            f"abs({velocity}) if {phase} == 0 else "
            f"-abs({velocity}) if {phase} == {span} else "
            f"{velocity} if {phase} < {span} else -{velocity}"
        )
    updates[f"{prefix}_heading"] = f"atan2({vy}, {vx})"
    transition = dict(
        name=f"Move_{prefix}",
        duration=0.05,
        input_arcs={token: 1},
        output_arcs={token: 1},
        action_updates=updates,
    )
    obj = dict(
        id=prefix,
        type="robot",
        x=x,
        y=y,
        radius=f"{prefix}_radius",
        theta=f"{prefix}_heading",
        heading_scale=0.8,
        dy=VIEW_Y_OFFSET,
        label=prefix,
        color=["blue", "green", "orange", "red", "yellow"][index % 5],
    )
    return marking, transition, obj


def prepare(output, count=5, seed=42, radius=14):
    if not 1 <= count <= 20:
        raise ValueError("Choose between 1 and 20 robots")
    if not math.isfinite(radius) or not 0 < radius < 265:
        raise ValueError("Radius must be finite and between 0 and 265 (exclusive)")
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    rng = random.Random(seed)
    model = dict(
        delta_t=0.05, selection_policy="priority", marking=dict(ARENA, dt=0.05), transitions=[]
    )
    scene = dict(
        model="net.yaml",
        window=dict(width=1280, height=820, fps=30, title="One robot subnet, multiple instances"),
        simulation=dict(auto_start=False, steps_per_second=20, max_steps=2000),
        layout=dict(right_panel_width=470),
        world=dict(background=[25, 26, 30]),
        panels=dict(show_marking=True, show_controls=True, show_timeline=True, show_chart=True),
        hud=dict(places=["r1_x", "r1_y", "r1_vx", "r1_vy"]),
        chart=dict(series=["r1_x", "r1_y"], height=200, max_points=500),
        timeline=dict(
            height=180,
            max_points=500,
            transitions=[f"Move_r{i}" for i in range(1, min(count, 5) + 1)],
        ),
        objects=[],
    )
    for i in range(1, count + 1):
        marking, t, obj = robot(i, rng, radius)
        model["marking"].update(marking)
        model["transitions"].append(t)
        scene["objects"].append(obj)
    scene["objects"].insert(
        # Rectangles use their top-left corner, not their center.
        0,
        dict(
            id="bounds",
            type="rect",
            x=50,
            y=50,
            dy=VIEW_Y_OFFSET,
            width=650,
            height=530,
            color=[45, 55, 65],
        ),
    )
    for name, obj in [("net.yaml", model), ("scene.yaml", scene)]:
        (output / name).write_text(yaml.safe_dump(obj, sort_keys=False))
    print(f"Created {count} robot subnets in {output}/net.yaml and scene.yaml (seed {seed})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--radius", type=float, default=14, help="Robot body radius in scene units")
    args = parser.parse_args()
    prepare(args.output, args.count, args.seed, args.radius)
