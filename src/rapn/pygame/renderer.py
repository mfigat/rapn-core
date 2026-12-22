from __future__ import annotations

import logging
import math
from functools import lru_cache
from typing import Any

import pygame

from rapn.core.actions import terrain_height_gaussian

from .widgets import LiveChart, TimelinePanel

COLORS = {
    "white": (245, 245, 245),
    "black": (20, 20, 24),
    "gray": (120, 120, 125),
    "red": (231, 76, 60),
    "green": (46, 204, 113),
    "blue": (52, 152, 219),
    "yellow": (241, 196, 15),
    "orange": (230, 126, 34),
    "purple": (155, 89, 182),
}


def col(v: Any, default: str = "blue"):
    if isinstance(v, str):
        return COLORS.get(v, COLORS[default])
    if isinstance(v, (list, tuple)) and len(v) >= 4:
        return int(v[0]), int(v[1]), int(v[2]), int(v[3])
    if isinstance(v, (list, tuple)) and len(v) >= 3:
        return int(v[0]), int(v[1]), int(v[2])
    return COLORS[default]


def val(m: dict[str, Any], s: Any, default: float = 0.0) -> float:
    if isinstance(s, str):
        try:
            return float(m.get(s, default))
        except Exception:
            return default
    try:
        return float(s)
    except Exception:
        return default


def coord(m: dict[str, Any], o: dict[str, Any], axis: str, default: float = 0.0) -> float:
    raw = o.get(axis, default)
    v = val(m, raw, default)

    # Najpierw szuka np. x2_scale, x2_offset
    scale = o.get(f"{axis}_scale")
    offset = o.get(f"{axis}_offset")

    # Fall back to the general x_scale when x2_scale is not provided.
    if scale is None and axis.startswith("x"):
        scale = o.get("x_scale")
        offset = o.get("x_offset", offset)

    if scale is None and axis.startswith("y"):
        scale = o.get("y_scale")
        offset = o.get("y_offset", offset)

    if scale is not None:
        v = float(offset or 0.0) + float(scale) * v

    return v


@lru_cache(maxsize=256)
def _warn_visibility_expression(expression: str, default: bool, error_type: str) -> None:
    # Bound memory and avoid repeating the same diagnostic on every rendered frame.
    logging.getLogger(__name__).warning(
        "Could not evaluate visible_if %r (%s); using fallback %s. "
        "Check the expression and marking names in the scene configuration.",
        expression,
        error_type,
        default,
    )


def truth(m: dict[str, Any], s: Any, default: bool = True) -> bool:
    if s is None:
        return default

    if isinstance(s, str):
        # Case 1: visible_if: sample_available
        if s in m:
            try:
                return bool(float(m.get(s, 0)))
            except Exception:
                return bool(m.get(s))

        # Case 2: visible_if: "mission_phase == 4"
        try:
            return bool(eval(s, {"__builtins__": {}}, m))
        except Exception as exc:
            _warn_visibility_expression(s, default, type(exc).__name__)
            return default

    return bool(s)


# This function formats a string using the provided mapping. If formatting fails, it returns the original string.
def fmt(m: dict[str, Any], s: Any) -> str:

    formatted = {}

    for k, v in m.items():
        if isinstance(v, float) and v.is_integer():
            formatted[k] = int(v)
        else:
            formatted[k] = v

    text = str(s)

    try:
        return text.format(**formatted)
    except Exception:
        return text


def motion_object(obj, execution_log, time):
    """Animate a schematic route from recorded task progress; never change the model."""
    routes = obj.get("transition_motion", {})
    if not routes:
        return obj
    # Records can be reordered when old completed entries are trimmed.
    candidates = [
        (float(e.get("start_time") or 0), i, e)
        for i, e in enumerate(execution_log)
        if e.get("event_type") == "transition"
        and e.get("name") in routes
        and float(e.get("start_time") or 0) <= time
    ]
    if not candidates:
        return obj
    start, _, entry = max(candidates, key=lambda item: item[:2])
    route = routes[entry["name"]]
    end = entry.get("end_time")
    elapsed = max(0.0, min(time, float(end)) - start) if end is not None else max(0.0, time - start)
    duration = float(entry.get("duration") or 0)
    progress = min(1.0, elapsed / duration) if duration > 0 else 1.0
    return dict(
        obj,
        **{
            axis: float(route["from"][i])
            + progress * (float(route["to"][i]) - float(route["from"][i]))
            for i, axis in enumerate(("x", "y"))
        },
    )


class Renderer:
    def __init__(self, scene):
        self.scene = scene
        self.font = None
        self.small = None
        self.chart = LiveChart(
            scene.chart.get("series", []),
            scene.chart.get("max_points", 1000),
            history_time_window=scene.simulation.get("history_time_window", 60.0),
        )

        # Timeline panel:
        timeline_cfg = scene.timeline

        self.timeline_include = set(
            timeline_cfg.get("transitions", []) or []
        )  # if empty or None, include all transitions
        self.timeline_exclude = set(
            timeline_cfg.get("exclude_transitions", []) or []
        )  # transitions to exclude from timeline (even if they are in the include list or if include is empty)

        self.timeline = TimelinePanel(
            scene.timeline.get("transitions", []),
            scene.timeline.get("max_points", 1000),
        )

        # Trail points for objects that leave a trail (e.g., robots). Each entry is a list of (x, y) tuples.
        trail_cfg = scene.raw.get("trail", {})

        self.trail_points = []
        self.max_points = int(trail_cfg.get("max_points", 500))
        self.trail_color = col(trail_cfg.get("color", [80, 200, 255]), "blue")
        self.trail_width = int(trail_cfg.get("width", 2))

    def sample(self, t, m):
        self.chart.add(t, m)

    def draw(
        self,
        screen,
        adapter,
        running: bool,
        history_time_window: float = 60.0,
        simulation_speed: float = 1.0,
    ):

        current_time = adapter.time
        window = history_time_window  # seconds of history to show in the chart and timeline

        t1 = current_time
        t0 = max(0.0, t1 - window)

        if t1 <= t0:
            t1 = t0 + 1.0

        if self.font is None:
            self.font = pygame.font.SysFont("monospace", 16)
            self.small = pygame.font.SysFont("monospace", 13)

        screen.fill(col(self.scene.world.get("background", "black"), "black"))

        m = adapter.marking

        # Draw terrain heightmaps first to ensure they are in the background
        for o in self.scene.objects:
            if o.get("type") == "terrain_heightmap" and truth(m, o.get("visible_if"), True):
                self._object(screen, o, m)

        # ==========================================
        # Trail update
        # ==========================================

        trail_cfg = self.scene.raw.get("trail", {})
        if trail_cfg.get("enabled", False):
            x_key = trail_cfg.get("x")
            y_key = trail_cfg.get("y")

            if x_key in m and y_key in m:
                x = float(m[x_key])
                y = float(m[y_key])

                if not self.trail_points or self.trail_points[-1] != (x, y):
                    self.trail_points.append((x, y))

                max_points = int(trail_cfg.get("max_points", 800))

                if len(self.trail_points) > max_points:
                    self.trail_points = self.trail_points[-max_points:]

        # ========================================== END of trail update =================================

        # Draw grid if enabled in the terrain_heightmap object
        self._grid(screen)

        # Draw trail (after grid but before objects)
        self._trail(screen)

        # Draw day-night overlay if enabled in the terrain_heightmap object
        if self.scene.panels.get("show_day_night", False):
            self._day_night_overlay(screen, m)

        # Draw other objects on top of the terrain
        for o in self.scene.objects:
            if o.get("type") != "terrain_heightmap" and truth(m, o.get("visible_if"), True):
                animated = (
                    motion_object(o, adapter.execution_log, current_time)
                    if o.get("transition_motion")
                    else o
                )
                self._object(screen, animated, m)

        show_height_legend = self.scene.panels.get("show_height_legend", True)
        show_info = self.scene.panels.get("show_info", True)
        show_marking = self.scene.panels.get("show_marking", True)

        if show_height_legend:
            self._height_legend(screen, m)

        hud_bottom = 10
        if show_info:
            hud_bottom = self._hud(screen, adapter, running, simulation_speed=simulation_speed)

        if show_marking:
            top = hud_bottom
            self._state_panel(screen, adapter, top_offset=top)

        rw = self.scene.raw.get("layout", {}).get("right_panel_width", 440)

        if self.scene.panels.get("show_chart", True):
            h = self.scene.chart.get("height", 220)
            self.chart.draw(
                screen,
                pygame.Rect(
                    screen.get_width() - rw - 10,
                    screen.get_height() - h - 10,
                    rw,
                    h,
                ),
                t0=t0,
                t1=t1,
            )

        if self.scene.panels.get("show_timeline", True):
            h = self.scene.timeline.get("height", 160)
            y = screen.get_height() - h - 20

            if self.scene.panels.get("show_chart", True):
                y -= self.scene.chart.get("height", 220)

            # Apply timeline filters based on timeline_include/timeline_exclude lists
            filtered_log = []

            for e in adapter.execution_log:
                tr_name = (
                    e.get("transition")
                    or e.get("transition_id")
                    or e.get("name")
                    or e.get("transition_name")
                )

                if tr_name is None:
                    filtered_log.append(e)
                    continue

                if self.timeline_include and tr_name not in self.timeline_include:
                    continue

                if tr_name in self.timeline_exclude:
                    continue

                filtered_log.append(e)

            # Draw the timeline panel with the filtered log
            self.timeline.draw(
                screen,
                pygame.Rect(screen.get_width() - rw - 10, y, rw, h),
                filtered_log,
                t0=t0,
                t1=t1,
            )

            # self.timeline.draw(
            #     screen,
            #     pygame.Rect(screen.get_width() - rw - 10, y, rw, h),
            #     adapter.execution_log,
            #     t0=t0,
            #     t1=t1,
            # )

    # ================================================
    # Draw trail
    def _trail(self, screen):

        trail_cfg = self.scene.raw.get("trail", {})

        if not trail_cfg.get("enabled", False):
            return

        if len(self.trail_points) < 2:
            return

        alpha = int(trail_cfg.get("alpha", 120))

        points = [(int(x), int(y)) for x, y in self.trail_points]

        # transparent surface
        surf = pygame.Surface(screen.get_size(), pygame.SRCALPHA)

        color = (*self.trail_color[:3], alpha)

        pygame.draw.lines(
            surf,
            color,
            False,
            points,
            self.trail_width,
        )

        screen.blit(surf, (0, 0))

    # ===============================================

    def _grid(self, screen):
        g = self.scene.world.get("grid", {})
        if not g.get("enabled", True):
            return

        step = int(g.get("step", 50))
        c = col(g.get("color", [35, 35, 40]), "gray")

        for x in range(0, screen.get_width(), step):
            pygame.draw.line(screen, c, (x, 0), (x, screen.get_height()))

        for y in range(0, screen.get_height(), step):
            pygame.draw.line(screen, c, (0, y), (screen.get_width(), y))

    def _object(self, screen, o, m):
        x = coord(m, o, "x")
        y = coord(m, o, "y")

        dx = val(m, o.get("dx", 0), 0)
        dy = val(m, o.get("dy", 0), 0)

        x += dx
        y += dy

        c = col(o.get("color", "blue"), "blue")
        type = o.get("type", "circle")

        if type == "robot":
            r = int(val(m, o.get("radius", 18), 18))
            th = val(m, o.get("theta", 0), 0)
            heading_length = float(o.get("heading_scale", 1.6)) * r

            pygame.draw.circle(screen, c, (int(x), int(y)), r)
            pygame.draw.line(
                screen,
                COLORS["white"],
                (int(x), int(y)),
                (
                    int(x + heading_length * math.cos(th)),
                    int(y + heading_length * math.sin(th)),
                ),
                2,
            )

            # txt = self.small.render(str(o.get("label", o.get("id", "R"))), True, COLORS["white"])
            txt = self.small.render(fmt(m, o.get("label", o.get("id", "R"))), True, COLORS["white"])

            screen.blit(txt, txt.get_rect(center=(int(x), int(y))))

        ##########################################
        elif type == "circle":
            r = int(val(m, o.get("radius", 10), 10))

            outline = o.get("outline_color")
            outline_c = col(outline, "white") if outline is not None else None

            if len(c) == 4 or outline_c is not None:
                pad = 4
                surf = pygame.Surface((2 * r + 2 * pad, 2 * r + 2 * pad), pygame.SRCALPHA)
                center = (r + pad, r + pad)

                pygame.draw.circle(surf, c, center, r)

                if outline_c is not None:
                    pygame.draw.circle(surf, outline_c, center, r, width=2)

                screen.blit(surf, (int(x - r - pad), int(y - r - pad)))
            else:
                pygame.draw.circle(screen, c, (int(x), int(y)), r)

            label = o.get("label")
            if label:
                txt = self.small.render(fmt(m, label), True, COLORS["white"])
                screen.blit(txt, txt.get_rect(center=(int(x), int(y))))

        ##########################################

        elif type == "label":
            screen.blit(
                self.font.render(fmt(m, o.get("text", o.get("id", "label"))), True, c),
                (int(x), int(y)),
            )

        ##########################################

        elif type == "rect":
            w = int(val(m, o.get("width", 40), 40))
            h = int(val(m, o.get("height", 40), 40))

            pygame.draw.rect(
                screen,
                c,
                pygame.Rect(int(x), int(y), w, h),
            )

            label = o.get("label")
            if label:
                txt = self.small.render(fmt(m, label), True, COLORS["white"])
                screen.blit(txt, txt.get_rect(center=(int(x + w / 2), int(y - 12))))

        ##########################################
        elif type == "spring":
            x1 = coord(m, o, "x1")
            y1 = coord(m, o, "y1")
            x2 = coord(m, o, "x2")
            y2 = coord(m, o, "y2")

            coils = int(o.get("coils", 10))
            amp = float(o.get("amplitude", 10))

            dx = x2 - x1
            dy = y2 - y1
            length = math.hypot(dx, dy)

            if length < 1:
                return

            ux = dx / length
            uy = dy / length

            px = -uy
            py = ux

            points = []
            segments = coils * 2

            for i in range(segments + 1):
                t = i / segments
                bx = x1 + dx * t
                by = y1 + dy * t

                offset = amp if i % 2 == 0 else -amp
                if i == 0 or i == segments:
                    offset = 0

                sx = bx + px * offset
                sy = by + py * offset

                points.append((int(sx), int(sy)))

            pygame.draw.lines(screen, c, False, points, 2)
        elif type == "line":
            x1 = coord(m, o, "x1")
            y1 = coord(m, o, "y1")
            x2 = coord(m, o, "x2")
            y2 = coord(m, o, "y2")
            width = int(o.get("width", 3))

            pygame.draw.line(
                screen,
                c,
                (int(x1), int(y1)),
                (int(x2), int(y2)),
                width,
            )
        ##########################
        elif type == "solar_panel":
            th = val(m, o.get("theta", 0), 0)
            side = float(o.get("side", 1))

            side_offset = float(o.get("side_offset", 32))
            forward_offset = float(o.get("forward_offset", 0))

            w = int(val(m, o.get("width", 24), 24))
            h = int(val(m, o.get("height", 14), 14))

            cx = x + forward_offset * math.cos(th) + side * side_offset * math.cos(th + math.pi / 2)
            cy = y + forward_offset * math.sin(th) + side * side_offset * math.sin(th + math.pi / 2)

            rect = pygame.Surface((w, h), pygame.SRCALPHA)
            rect.fill(c)

            rotated = pygame.transform.rotate(rect, -math.degrees(th))
            screen.blit(rotated, rotated.get_rect(center=(int(cx), int(cy))))
        ##########################

        elif type == "terrain_heightmap":
            x0 = int(val(m, o.get("x", 0), 0))
            y0 = int(val(m, o.get("y", 0), 0))
            cols = int(val(m, o.get("cols", 45), 45))
            rows = int(val(m, o.get("rows", 32), 32))
            cell = int(val(m, o.get("cell", 20), 20))

            cx = val(m, o.get("cx", 600), 600)
            cy = val(m, o.get("cy", 350), 350)
            sx = val(m, o.get("sx", 180), 180)
            sy = val(m, o.get("sy", 120), 120)
            terrain_height = val(m, o.get("terrain_height", 40), 40)

            for i in range(cols):
                for j in range(rows):
                    px = x0 + i * cell
                    py = y0 + j * cell

                    h = terrain_height_gaussian(px, py, cx, cy, sx, sy, terrain_height)

                    max_abs_h = max(1.0, abs(terrain_height))
                    ratio = max(-1.0, min(1.0, h / max_abs_h))

                    if ratio >= 0.0:
                        # Hill: brighter orange/brown
                        a = ratio
                        color = (
                            int(80 + 120 * a),
                            int(55 + 55 * a),
                            int(35 + 15 * a),
                        )
                    else:
                        # Valley/crater: darker brown
                        a = abs(ratio)
                        color = (
                            int(80 - 35 * a),
                            int(55 - 30 * a),
                            int(35 - 20 * a),
                        )
                    pygame.draw.rect(
                        screen,
                        color,
                        pygame.Rect(px, py, cell, cell),
                    )

        ##########################
        else:
            # use coordinates with scaling and offset if provided
            x = coord(m, o, "x")
            y = coord(m, o, "y")

            if type == "circle":
                pygame.draw.circle(
                    screen, c, (int(x), int(y)), int(val(m, o.get("radius", 10), 10))
                )

            elif type == "robot":
                r = int(val(m, o.get("radius", 18), 18))
                th = val(m, o.get("theta", 0), 0)

                pygame.draw.circle(screen, c, (int(x), int(y)), r)
                pygame.draw.line(
                    screen,
                    COLORS["white"],
                    (int(x), int(y)),
                    (
                        int(x + heading_length * math.cos(th)),
                        int(y + heading_length * math.sin(th)),
                    ),
                    2,
                )
            ########################################## end of spring

    """
    This method draws the heads-up display (HUD) on the screen.
    """

    def _hud(self, screen, a, running, simulation_speed: float = 1.0):
        status = "terminated" if a.terminated else ("running" if running else "paused")
        lines = [
            "Options: +/- speed | 0 speed=1x | C chart | H height | I info | M marking | R reset | S step | SPACE run/pause | T timeline | ESC/Q quit",
            f"time={a.time:.2f}s step={a.step_count} {status} requested={simulation_speed:g}x "
            f"actual={self.scene.raw.get('_measured_realtime', 0):.1f} sim-s/s "
            f"({self.scene.raw.get('_measured_sps', 0):.0f} steps/s) "
            + ("COMPUTE LIMIT" if self.scene.raw.get("_speed_limited") else ""),
            "enabled: " + (", ".join(a.enabled[:5]) if a.enabled else "-"),
            "active: " + (", ".join(a.active[:5]) if a.active else "-"),
        ]

        # additional info for selected parameter
        selected = self.scene.raw.get("_selected_parameter")
        if selected:
            place = selected.get("place")
            label = selected.get("label", place)
            step = selected.get("step", 1.0)
            value = float(a.marking.get(place, 0.0))

            slider_min = float(selected.get("min", -10.0))
            slider_max = float(selected.get("max", 10.0))
            ratio = (value - slider_min) / max(1e-9, slider_max - slider_min)
            ratio = max(0.0, min(1.0, ratio))

            bar_len = 24
            filled = int(ratio * bar_len)
            bar = "█" * filled + "░" * (bar_len - filled)

            lines.append(f"selected: [{place}] {label} = {value:.3f}, step={step}")
            lines.append(f"slider: {slider_min:g} |{bar}| {slider_max:g}")

        y = 10
        for i, line in enumerate(lines):
            if i == 0:
                color = COLORS["yellow"]
            elif i in (1, 2, 3):
                color = COLORS["blue"]
            else:
                color = COLORS["white"]

            txt = self.font.render(line, True, color)

            bg = pygame.Surface((txt.get_width() + 8, txt.get_height() + 4), pygame.SRCALPHA)

            bg.fill((0, 0, 0, 150))
            screen.blit(bg, (6, y - 2))
            screen.blit(txt, (10, y))
            y += txt.get_height() + 6
        return y + 4

    # This method draws the current state of the simulation, including the marking of places.
    def _state_panel(self, screen, a, top_offset=110):

        hud = self.scene.raw.get("hud", {})
        places = hud.get("places")
        if not places:
            places = sorted(a.marking.keys())

        x = 10
        y = top_offset
        line_h = self.font.get_height() + 5

        max_lines = max(1, (screen.get_height() - top_offset - 10) // line_h - 1)
        scroll = int(self.scene.raw.get("_marking_scroll", 0))
        scroll = max(0, min(scroll, max(0, len(places) - max_lines)))
        visible_places = places[scroll : scroll + max_lines]

        lines = [f"Marking: {scroll + 1}-{scroll + len(visible_places)} / {len(places)}"]

        for k in visible_places:
            value = a.marking.get(k, 0)
            if isinstance(value, float):
                value = f"{value:.3f}"
            lines.append(f"  {k}: {value}")

        for line in lines:
            txt = self.font.render(line, True, COLORS["white"])
            bg = pygame.Surface((260, txt.get_height() + 4), pygame.SRCALPHA)
            bg.fill((0, 0, 0, 150))
            screen.blit(bg, (x - 4, y - 2))
            screen.blit(txt, (x, y))
            y += line_h

    # Legend for heightmap colors:
    def _height_legend(self, screen, m):
        terrain = None
        for o in self.scene.objects:
            if o.get("type") == "terrain_heightmap":
                terrain = o
                break

        if terrain is None:
            return

        terrain_height = val(m, terrain.get("terrain_height", 40), 40)

        min_h = min(0.0, terrain_height)
        max_h = max(0.0, terrain_height)
        span = max(1.0, max_h - min_h)
        max_abs_h = max(1.0, abs(min_h), abs(max_h))

        RIGHT_MARGIN = 85
        x = screen.get_width() - RIGHT_MARGIN
        y = 90
        w = 22
        h = 260

        # background
        bg = pygame.Surface((105, h + 70), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 120))
        screen.blit(bg, (x - 25, y - 45))

        title = self.small.render("Elevation", True, COLORS["white"])
        screen.blit(title, (x - 18, y - 32))

        # vertical gradient: top = max_h, bottom = min_h
        for i in range(h):
            t = i / max(1, h - 1)
            value = max_h - t * span
            norm = value / max_abs_h

            if norm >= 0.0:
                # hill / positive elevation
                a = min(1.0, norm)
                color = (
                    int(80 + 120 * a),
                    int(55 + 55 * a),
                    int(35 + 15 * a),
                )
            else:
                # valley / negative elevation
                a = min(1.0, abs(norm))
                color = (
                    int(80 - 35 * a),
                    int(55 - 30 * a),
                    int(35 - 20 * a),
                )

            pygame.draw.line(screen, color, (x, y + i), (x + w, y + i))

        pygame.draw.rect(screen, COLORS["white"], pygame.Rect(x, y, w, h), 1)

        # ticks
        ticks = [0.0, 0.25, 0.5, 0.75, 1.0]

        for t in ticks:
            ty = y + int(t * h)
            value = max_h - t * span

            pygame.draw.line(
                screen,
                COLORS["white"],
                (x + w, ty),
                (x + w + 6, ty),
                1,
            )

            label = self.small.render(f"{value:.0f} m", True, COLORS["white"])
            screen.blit(label, (x + w + 10, ty - 7))

    # Solar phase overlay: a moving boundary between day and night that changes position based on the current time in the simulation, creating a dynamic day-night cycle effect on the terrain.
    def _day_night_overlay(self, screen, m):
        w = screen.get_width()
        h = screen.get_height()

        nx = val(m, "sun_nx", 1.0)
        ny = val(m, "sun_ny", 0.0)

        sunrise = val(m, "sunrise_pos", 0.0)
        sunset = val(m, "sunset_pos", w)

        line_len = int(math.hypot(w, h)) * 2

        # direction vector of terminator lines, perpendicular to normal
        dx = -ny
        dy = nx

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 95))  # night everywhere

        sun_pos_offset = val(m, "sun_pos_offset", 0.0)

        def point_on_line(pos):
            p = pos - sun_pos_offset
            return nx * p, ny * p

        def line_points(pos):
            cx, cy = point_on_line(pos)
            return (
                (cx - dx * line_len, cy - dy * line_len),
                (cx + dx * line_len, cy + dy * line_len),
            )

        p1a, p1b = line_points(sunrise)
        p2a, p2b = line_points(sunset)

        path_len = max(1e-6, val(m, "sun_path_length", max(w, h)))

        # Day band between sunrise and sunset.
        # This handles the non-wrapped case.
        if sunrise <= sunset:
            day_poly = [p1a, p1b, p2b, p2a]
            pygame.draw.polygon(overlay, (0, 0, 0, 0), day_poly)
        else:
            # Wrapped day band: draw two bands.

            p0a, p0b = line_points(0)
            pLa, pLb = line_points(path_len)

            day_poly_1 = [p1a, p1b, pLb, pLa]
            day_poly_2 = [p0a, p0b, p2b, p2a]

            pygame.draw.polygon(overlay, (0, 0, 0, 0), day_poly_1)
            pygame.draw.polygon(overlay, (0, 0, 0, 0), day_poly_2)

        screen.blit(overlay, (0, 0))

        # Draw boundaries
        for pos, color in [
            (sunrise, (255, 220, 120)),
            (sunset, (255, 160, 80)),
        ]:
            a, b = line_points(pos)
            pygame.draw.line(
                screen,
                color,
                (int(a[0]), int(a[1])),
                (int(b[0]), int(b[1])),
                2,
            )

        # Labels moving with the day/night band
        day_mid = (sunrise + 0.5 * ((sunset - sunrise) % path_len)) % path_len
        night_mid = (day_mid + 0.5 * path_len) % path_len

        def label_pos(pos):
            cx, cy = point_on_line(pos)
            return int(cx), int(cy)

        day_x, day_y = label_pos(day_mid)
        night_x, night_y = label_pos(night_mid)

        day_x = max(10, min(w - 80, day_x))
        day_y = max(10, min(h - 30, day_y))

        night_x = max(10, min(w - 90, night_x))
        night_y = max(10, min(h - 30, night_y))

        screen.blit(self.small.render("DAY", True, COLORS["white"]), (day_x, day_y))
        screen.blit(self.small.render("NIGHT", True, COLORS["white"]), (night_x, night_y))
