"""Optional Manim scene for a validated replay; dependency imports are lazy."""

from __future__ import annotations

import json
import math
import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path

from .replay import ARC_FIELDS, Replay


def layout(replay: Replay) -> tuple[dict, list]:
    """Use only the dot executable; the Python graphviz/viz extra is unnecessary."""
    if not shutil.which("dot"):
        raise RuntimeError("Graphviz dot is required: on Debian/Ubuntu install graphviz")
    topo = replay.topology
    nodes = [("p", p) for p in topo.places] + [("t", t) for t in topo.transitions]
    keys = {node: f"n{i}" for i, node in enumerate(nodes)}
    lines = ["digraph G { graph [rankdir=LR, nodesep=1.2, ranksep=1.0];"]
    for (kind, name), key in keys.items():
        shape = "circle" if kind == "p" else "box"
        lines.append(f"{key} [label={json.dumps(name)}, shape={shape}, width=1.6, height=1.6];")
    styles = {}
    for name, t in topo.transitions.items():
        for field in ARC_FIELDS:
            for place, weight in t.get(field, {}).items():
                ends = [("p", place), ("t", name)]
                if field not in {"input_arcs", "inhibitor_arcs"}:
                    ends.reverse()
                a, b = [keys[x] for x in ends]
                color = (
                    "purple"
                    if field.startswith("fire_failure")
                    else "red"
                    if "failure" in field
                    else "orange"
                    if field == "inhibitor_arcs"
                    else "gray"
                )
                # Explicit edge labels preserve weights and failure/inhibitor semantics.
                label = str(weight) if weight != 1 else ""
                if "failure" in field:
                    label = str(weight) if weight != 1 else ""
                if field == "inhibitor_arcs":
                    label = f"inhibit {weight}"
                lines.append(f"{a} -> {b} [label={json.dumps(label)}, color={color}];")
                styles[(a, b, color)] = field
    lines.append("}")
    result = subprocess.run(
        ["dot", "-Tplain"], input="\n".join(lines), text=True, capture_output=True, check=True
    )
    positions, edges = {}, []
    inverse = {v: k for k, v in keys.items()}
    for line in result.stdout.splitlines():
        parts = shlex.split(line)
        if parts[0] == "node":
            positions[inverse[parts[1]]] = tuple(map(float, parts[2:6]))
        elif parts[0] == "edge":
            count = int(parts[3])
            stop = 4 + 2 * count
            coords = list(map(float, parts[4:stop]))
            points = list(zip(coords[::2], coords[1::2], strict=True))
            label = (
                (parts[stop], float(parts[stop + 1]), float(parts[stop + 2]))
                if len(parts) > stop + 2
                else None
            )
            edges.append((points, label, styles[(parts[1], parts[2], parts[-1])]))
    return positions, edges


def render(
    replay: Replay, output: Path, *, watch: list[str], speed: float = 1.0, fps: int = 30
) -> None:
    try:
        import numpy as np
        from manim import (
            Circle,
            CubicBezier,
            DashedVMobject,
            DecimalNumber,
            Dot,
            Line,
            Rectangle,
            Scene,
            Text,
            Triangle,
            ValueTracker,
            VGroup,
            linear,
            tempconfig,
        )
    except ImportError as exc:
        raise RuntimeError(
            "Manim renderer is not installed. From a source checkout run: python -m pip install -e '.[manim]'. See docs/installation.md for Cairo/Pango dependencies."
        ) from exc
    positions, edges = layout(replay)
    if not 1 <= len(positions) <= 24:
        raise ValueError("Replay needs 1–24 visible nodes")
    fields = list(dict.fromkeys(replay.topology.resources + watch))
    if len(fields) > 4:
        raise ValueError("At most four resource/watch fields fit the replay MVP panel")
    for field in fields:
        if any(field not in s["marking"] for s in replay.steps):
            raise ValueError(f"Watched field {field!r} is missing from some states")
    bg, white, muted = "#131C28", "#EEF4FA", "#A5B6C7"
    blue, green, orange, red = "#60A5FA", "#50D6AD", "#FBBF63", "#FB7185"
    xs = [p[0] for p in positions.values()]
    ys = [p[1] for p in positions.values()]
    scale = min(9.0 / (max(xs) - min(xs) + 2.5), 3.8 / (max(ys) - min(ys) + 2.0))

    tall = max(ys) - min(ys) > max(xs) - min(xs)

    def point(x, y):
        return np.array(
            [
                (x - (max(xs) + min(xs)) / 2) * scale - 2.4,
                (y - (max(ys) + min(ys)) / 2) * scale + 0.45,
                0,
            ]
        )

    def text(value, size=22, color=white, max_width=3.7):
        obj = Text(str(value), font="DejaVu Sans", font_size=size, color=color)
        if obj.width > max_width:
            obj.scale_to_fit_width(max_width)
        return obj

    class TraceScene(Scene):
        def construct(self):
            self.add(text("RAPN execution replay", 32, max_width=12).move_to([-3.8, 3.55, 0]))
            self.add(
                text(
                    "Red failure outputs: dotted = firing, dashed = completion", 15, muted, 8
                ).move_to([-3.9, 3.05, 0])
            )
            self.add(Line([2.5, -2.6, 0], [2.5, 3.2, 0], color="#344355"))
            for points, label, field in edges:
                color = red if "failure" in field else orange if "inhibitor" in field else muted
                curves = VGroup()
                for i in range(0, len(points) - 1, 3):
                    if i + 3 < len(points):
                        curves.add(
                            CubicBezier(
                                *[point(*p) for p in points[i : i + 4]], color=color, stroke_width=2
                            )
                        )
                self.add(
                    VGroup(
                        *[
                            DashedVMobject(c, num_dashes=40 if field.startswith("fire") else 14)
                            for c in curves
                        ]
                    )
                    if "failure" in field
                    else curves
                )
                tip = point(*points[-1])
                prev = point(*points[-2])
                if "inhibitor" in field:
                    self.add(
                        Circle(radius=0.055, color=color, fill_color=bg, fill_opacity=1).move_to(
                            tip
                        )
                    )
                else:
                    angle = math.atan2(*(tip - prev)[[1, 0]])
                    self.add(
                        Triangle(color=color, fill_opacity=1)
                        .scale(0.065)
                        .rotate(angle - math.pi / 2)
                        .move_to(tip)
                    )
                if label:
                    self.add(text(label[0], 14, color, 2).move_to(point(label[1], label[2])))
            shapes = {}
            for (kind, name), (x, y, _w, _h) in positions.items():
                pos = point(x, y)
                shape = (
                    Circle(radius=0.28, color=white, fill_color=bg, fill_opacity=1)
                    if kind == "p"
                    else Rectangle(
                        width=0.24, height=0.65, color=white, fill_color=bg, fill_opacity=1
                    )
                )
                shape.move_to(pos)
                shapes[(kind, name)] = shape
                self.add(shape)
                self.add(
                    text(name, 19, max_width=1.9).move_to(
                        pos
                        + (
                            [-0.8, 0, 0]
                            if kind == "p" and tall
                            else [1.35, 0.12, 0]
                            if tall
                            else [0, -0.62 if kind == "p" else 0.65, 0]
                        )
                    )
                )
            clock = ValueTracker(0)
            clock_label = text("Model time", 20).move_to([3.65, 2.85, 0])
            clock_number = DecimalNumber(
                0, mob_class=Text, num_decimal_places=2, font_size=26, color=white
            ).move_to([5.8, 2.85, 0])
            clock_number.add_updater(lambda m: m.set_value(clock.get_value()))
            self.add(clock_label, clock_number)
            dynamic = VGroup()
            times = sorted(
                set(
                    [0.0, replay.end_time]
                    + [s["time"] for s in replay.steps]
                    + [e["time"] for e in replay.events]
                )
            )
            # Float noise from accumulated delta_t is not a distinct physical instant.
            merged = []
            for time in times:
                if not merged or time - merged[-1] > 1e-8:
                    merged.append(time)
            for index, time in enumerate(merged):
                self.remove(dynamic)
                dynamic = VGroup()
                state = replay.state_at(time)
                active = replay.active_at(time)
                recent = [
                    e
                    for e in replay.events
                    if e["time"] <= time + 1e-9 and e["time"] >= time - 1e-8
                ]
                active_names = {e["name"] for e in active}
                for (kind, name), shape in shapes.items():
                    if kind == "p":
                        value = state["marking"][name]
                        token = (
                            Dot(radius=0.085, color=green)
                            if value == 1
                            else text(f"{value:g}", 19, max_width=0.45)
                        )
                        dynamic.add(token.move_to(shape.get_center()))
                    else:
                        enabled = name in state["enabled_transitions"]
                        flagged = [e for e in recent if e["name"] == name]
                        color = green if name in active_names else orange if enabled else white
                        symbol = "ACTIVE" if name in active_names else "ENABLED" if enabled else ""
                        if not symbol and flagged:
                            symbol = "/".join(dict.fromkeys(e["kind"].upper() for e in flagged))
                            color = red if any(e["kind"] == "failed" for e in flagged) else blue
                        shape.set_stroke(color, width=5 if name in active_names else 2)
                        shape.set_fill(color, opacity=0.3 if name in active_names else 0.05)
                        if symbol:
                            dynamic.add(
                                text(symbol, 12, color, 1.7).move_to(
                                    shape.get_center()
                                    + ([1.35, -0.25, 0] if tall else [0, -0.65, 0])
                                )
                            )
                dynamic.add(
                    text(f"State sampled at {state['time']:.2f}", 16, muted).move_to(
                        [4.75, 2.38, 0]
                    )
                )
                active_text = ", ".join(f"{e['name']} #{e['id']}" for e in active) or "none"
                dynamic.add(text("Active executions", 18, green).move_to([4.75, 1.97, 0]))
                dynamic.add(text(active_text, 20, green).move_to([4.75, 1.57, 0]))
                for row, field in enumerate(fields):
                    y = 1.0 - row * 0.77
                    value = state["marking"][field]
                    dynamic.add(text(f"{field}: {value:g}", 23).move_to([4.75, y, 0]))
                    if field in replay.topology.resources and field in replay.topology.limits:
                        lo, hi = replay.topology.limits[field]
                        ratio = min(1, max(0, (value - lo) / (hi - lo)))
                        dynamic.add(
                            Rectangle(width=2.6, height=0.14, color=muted).move_to(
                                [4.5, y - 0.3, 0]
                            )
                        )
                        if ratio:
                            dynamic.add(
                                Rectangle(
                                    width=2.6 * ratio,
                                    height=0.14,
                                    fill_color=green,
                                    fill_opacity=1,
                                    stroke_width=0,
                                ).move_to([3.2 + 1.3 * ratio, y - 0.3, 0])
                            )
                        dynamic.add(
                            text(f"[{lo:g}, {hi:g}]", 13, muted, 1).move_to([6.2, y - 0.3, 0])
                        )
                notable = [
                    e for e in replay.events if e["time"] <= time + 1e-9 and e["kind"] != "blocked"
                ][-3:]
                for row, e in enumerate(notable):
                    ident = f" #{e['id']}" if e["id"] is not None else ""
                    dynamic.add(
                        text(
                            f"{e['time']:.2f}  {e['name']}{ident}: {e['kind']}", 16, muted, 12
                        ).move_to([-0.2, -2.8 - row * 0.3, 0])
                    )
                blocks = [e for e in recent if e["kind"] == "blocked"]
                summary = "Recorded blocks: " + (
                    ", ".join(dict.fromkeys(e["name"] for e in blocks))
                    if blocks
                    else "none at this instant (logging may be disabled)"
                )
                dynamic.add(text(summary, 14, orange, 12).move_to([0, -3.60, 0]))
                if blocks:
                    last = blocks[-1]
                    dynamic.add(
                        text(f"{last['name']}: {last['reason']}", 12, orange, 12).move_to(
                            [0, -3.88, 0]
                        )
                    )
                self.add(dynamic)
                clock.set_value(time)
                if index == 0:
                    self.wait(1)
                if index + 1 < len(merged):
                    nxt = merged[index + 1]
                    frames = round(nxt / speed * fps) - round(time / speed * fps)
                    if frames > 0:
                        self.play(
                            clock.animate.set_value(nxt), run_time=frames / fps, rate_func=linear
                        )
                else:
                    self.wait(1)

    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".rapn-render-", dir=output.parent) as tmp:
        with tempconfig(
            {
                "media_dir": tmp,
                "output_file": "replay",
                "pixel_width": 1920,
                "pixel_height": 1080,
                "frame_rate": fps,
                "background_color": bg,
                "disable_caching": True,
                "write_to_movie": True,
                "format": "mp4",
                "preview": False,
                "verbosity": "WARNING",
            }
        ):
            scene = TraceScene()
            scene.render()
            movie = Path(scene.renderer.file_writer.movie_file_path)
            if not movie.is_file() or movie.stat().st_size == 0:
                raise RuntimeError("Renderer produced no movie")
            os.replace(movie, output)
