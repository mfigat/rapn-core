from __future__ import annotations

from collections import deque
from typing import Any

import pygame

PALETTE = [
    (231, 76, 60),
    (52, 152, 219),
    (46, 204, 113),
    (241, 196, 15),
    (155, 89, 182),
    (230, 126, 34),
    (26, 188, 156),
    (236, 240, 241),
]

AXIS_LEFT_W = 52
LEGEND_W = 180
BOTTOM_PAD = 58

MAX_LABEL_LEN_TRUNCATED = 10  # max length for labels in legends and panels before truncation

MAX_POINTS = 1000


# Shorten long labels in legends and panels.
def truncate(s: str, max_len: int = 16) -> str:
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


class LiveChart:
    def __init__(
        self, series: list[str], max_points: int = MAX_POINTS, history_time_window: float = 60.0
    ):
        self.series = series
        self.max_points = max_points
        self.history_time_window = max(0.0, float(history_time_window))
        self.t = deque()
        self.y = {k: deque() for k in series}
        self.font = None

    def add(self, t: float, marking: dict[str, Any]):
        self.t.append(float(t))
        for k in self.series:
            try:
                v = float(marking.get(k, 0))
            except Exception:
                v = 0.0
            self.y[k].append(v)

        # Keep the entire displayed time interval even for high-rate models.
        # Preserve one boundary sample; storage is bounded by simulation time.
        cutoff = float(t) - self.history_time_window
        while len(self.t) > 2 and self.t[1] < cutoff:
            self.t.popleft()
            for values in self.y.values():
                values.popleft()

    def _visible_points(self, k, t0, t1):
        return [
            (t, v)
            for t, v in zip(self.t, self.y[k], strict=False)
            if t0 <= t <= t1 and v is not None
        ]

    def draw(self, surf, rect, t0=None, t1=None):
        if self.font is None:
            self.font = pygame.font.SysFont("monospace", 13)

        self._draw_background(surf, rect)

        if not self.series:
            return

        if len(self.t) < 1:
            t0, t1 = self._safe_time_window(t0, t1)
            plot, legend_x = self._layout(rect)
            self._draw_time_grid(surf, plot, t0, t1)
            self._draw_axes(surf, plot)
            return

        t0, t1 = self._compute_time_window(t0, t1)
        ymin, ymax = self._compute_y_range(t0, t1)

        plot, legend_x = self._layout(rect)

        self._draw_y_grid(surf, rect, plot, ymin, ymax)
        self._draw_time_grid(surf, plot, t0, t1)
        self._draw_axes(surf, plot)
        self._draw_series(surf, plot, t0, t1, ymin, ymax)
        self._draw_legend(surf, legend_x, plot)

    def _draw_background(self, surf, rect):
        bg = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        bg.fill((30, 30, 36, 140))
        surf.blit(bg, rect.topleft)

        pygame.draw.rect(surf, (90, 90, 95), rect, 1, border_radius=6)

        surf.blit(
            self.font.render("Marking/resources", True, (235, 235, 240)),
            (rect.x + 8, rect.y + 6),
        )

    def _layout(self, rect):
        plot = pygame.Rect(
            rect.x + AXIS_LEFT_W,
            rect.y + 30,
            rect.w - AXIS_LEFT_W - 12 - LEGEND_W,
            rect.h - BOTTOM_PAD,
        )
        legend_x = plot.right + 10
        return plot, legend_x

    def _safe_time_window(self, t0, t1):
        if t0 is None:
            t0 = 0.0
        if t1 is None:
            t1 = t0 + 1.0
        if t1 <= t0:
            t1 = t0 + 1.0
        return float(t0), float(t1)

    def _compute_time_window(self, t0, t1):
        if t0 is None:
            t0 = self.t[0]
        if t1 is None:
            t1 = self.t[-1]

        return self._safe_time_window(float(t0), float(t1))

    def _compute_y_range(self, t0, t1):
        vals = []

        for k in self.series:
            vals.extend(v for _, v in self._visible_points(k, t0, t1))

        if not vals:
            vals = [0.0, 1.0]

        ymin, ymax = min(vals), max(vals)

        if ymin == ymax:
            ymin -= 1.0
            ymax += 1.0
        else:
            margin = 0.08 * (ymax - ymin)
            ymin -= margin
            ymax += margin

        return ymin, ymax

    def _tx(self, plot, t0, t1, t):
        if t1 <= t0:
            t1 = t0 + 1.0
        t = max(t0, min(t1, t))
        return int(plot.left + plot.w * (t - t0) / (t1 - t0))

    def _ty(self, plot, ymin, ymax, v):
        if ymax <= ymin:
            ymax = ymin + 1.0
        return int(plot.bottom - plot.h * (v - ymin) / (ymax - ymin))

    def _draw_y_grid(self, surf, rect, plot, ymin, ymax):
        for j in range(5):
            r = j / 4
            value = ymax - r * (ymax - ymin)
            y = int(plot.top + r * plot.h)

            label = self.font.render(self._fmt_value(value), True, (170, 170, 175))
            label.set_alpha(150)

            pygame.draw.line(surf, (55, 55, 60), (plot.left, y), (plot.right, y))

            # values on the left, grid line across the plot
            x_right = rect.x + AXIS_LEFT_W - 6
            surf.blit(
                label,
                (
                    x_right - label.get_width(),
                    y - 7,
                ),  # align right and center vertically with the grid line
            )

    def _draw_time_grid(self, surf, plot, t0, t1):
        grid_dt = 10.0
        first = int(t0 // grid_dt) * grid_dt

        tt = first
        while tt <= t1:
            if tt >= t0:
                x = self._tx(plot, t0, t1, tt)
                pygame.draw.line(surf, (45, 45, 50), (x, plot.top), (x, plot.bottom))
                surf.blit(
                    self.font.render(f"{tt:g}s", True, (150, 150, 155)),
                    (x + 3, plot.bottom + 4),
                )
            tt += grid_dt

    def _draw_axes(self, surf, plot):
        pygame.draw.line(
            surf,
            (150, 150, 155),
            (plot.left, plot.bottom),
            (plot.right, plot.bottom),
        )
        pygame.draw.line(
            surf,
            (150, 150, 155),
            (plot.left, plot.top),
            (plot.left, plot.bottom),
        )

    def _xy(self, plot, t0, t1, ymin, ymax, t, v):
        return self._tx(plot, t0, t1, t), self._ty(plot, ymin, ymax, v)

    def _draw_series(self, surf, plot, t0, t1, ymin, ymax):
        for i, k in enumerate(self.series):
            col = PALETTE[i % len(PALETTE)]

            pts = [
                self._xy(plot, t0, t1, ymin, ymax, t, v) for t, v in self._visible_points(k, t0, t1)
            ]

            if len(pts) > 1:
                pygame.draw.lines(surf, col, False, pts, 2)
            elif pts:
                pygame.draw.circle(surf, col, pts[0], 2)

    def _draw_legend(self, surf, legend_x, plot):
        for i, k in enumerate(self.series):
            col = PALETTE[i % len(PALETTE)]
            legend_y = plot.top + i * 18

            last_value = self.y[k][-1] if self.y[k] else 0.0
            value = self._fmt_value(last_value)
            suffix = f": {value}"
            # Measure pixels, including the value, instead of assuming a fixed
            # character count will fit every font and number format.
            width = LEGEND_W - 10
            label = str(k)
            while label and self.font.size(label + suffix)[0] > width:
                label = label[:-1]
            if label != str(k):
                label = label[:-1] + "…" if label else ""
            surf.blit(
                self.font.render(label + suffix, True, col),
                (legend_x, legend_y),
            )

    def _fmt_value(self, v):
        v = float(v)
        av = abs(v)

        if abs(v) < 1e-6:
            return "0"

        if av >= 10000:
            return f"{v:.2e}"
        if av >= 100:
            return f"{v:.0f}"
        if av >= 10:
            return f"{v:.1f}"
        if av >= 1:
            return f"{v:.2f}"
        return f"{v:.3f}"


class TimelinePanel:
    def __init__(self, transitions: list[str], max_points: int = MAX_POINTS):
        self.transitions = transitions
        self.max_points = max_points
        self.font = None

    # prepare entries for timeline by filtering and taking last transitions, also compute time window if not provided
    def _prepare_entries(self, log):
        entries = [e for e in log if e.get("event_type") == "transition"]
        if self.transitions:
            entries = [e for e in entries if e.get("name") in self.transitions]
        return entries

    # compute time window for timeline based on entries if not provided
    def _compute_time_window(self, entries, t0, t1):
        starts = [float(e.get("start_time") or 0.0) for e in entries]
        ends = [
            float(
                e.get("end_time") if e.get("end_time") is not None else e.get("start_time") or 0.0
            )
            for e in entries
        ]

        if t0 is None or t1 is None:
            t0, t1 = min(starts), max(ends + starts)

        if t1 <= t0:
            t1 = t0 + 1.0

        return t0, t1

    # filter entries to those that are visible in the current time window
    def _filter_visible(self, entries, t0, t1):
        visible = []
        for e in entries:
            s = float(e.get("start_time") or 0.0)
            ee = e.get("end_time")
            ee = float(ee) if ee is not None else t1

            if s <= t1 and ee >= t0:
                visible.append(e)

        return visible

    # compute names of transitions to show in the timeline based on visible entries and provided transition list
    def _compute_names(self, visible_entries):
        names = self.transitions or sorted({e.get("name") for e in visible_entries})
        return [n for n in names if any(e.get("name") == n for e in visible_entries)]

    # compute layout of timeline plot and legend based on number of names to show
    def _layout(self, rect, names):

        plot = pygame.Rect(
            rect.x + AXIS_LEFT_W,
            rect.y + 30,
            rect.w - AXIS_LEFT_W - 12 - LEGEND_W,
            rect.h - BOTTOM_PAD,
        )
        legend_x = plot.right + 10
        lane_h = max(12, plot.h // max(1, len(names)))
        return plot, legend_x, lane_h

    # compute x coordinate for a given time value based on current time window and plot layout
    def _tx(self, plot, t0, t1, t):
        if t1 <= t0:
            t1 = t0 + 1.0

        t = max(t0, min(t1, t))
        return int(plot.left + plot.w * (t - t0) / (t1 - t0))

    # draw vertical time grid lines and labels on the timeline plot based on current time window and plot layout
    def _draw_time_grid(self, surf, plot, t0, t1):
        grid_dt = 10.0
        first = int(t0 // grid_dt) * grid_dt

        tt = first
        while tt <= t1:
            if tt >= t0:
                x = self._tx(plot, t0, t1, tt)
                pygame.draw.line(surf, (45, 45, 50), (x, plot.top), (x, plot.bottom))
                surf.blit(
                    self.font.render(f"{tt:g}s", True, (150, 150, 155)),
                    (x + 3, plot.bottom + 3),
                )
            tt += grid_dt

    # draw entries for each transition name on the timeline plot and corresponding legend labels based on visible entries and plot layout
    def _draw_entries(self, surf, visible_entries, names, plot, legend_x, lane_h, t0, t1):
        for i, name in enumerate(names):
            y = plot.top + i * lane_h
            col = PALETTE[i % len(PALETTE)]

            label = truncate(str(name), MAX_LABEL_LEN_TRUNCATED)
            surf.blit(self.font.render(label, True, col), (legend_x, y + 1))

            for e in visible_entries:
                if e.get("name") != name:
                    continue

                s = float(e.get("start_time") or 0.0)
                ee = e.get("end_time")
                ee = float(ee) if ee is not None else t1

                pygame.draw.rect(
                    surf,
                    col,
                    pygame.Rect(
                        self._tx(plot, t0, t1, s),
                        y + 2,
                        max(2, self._tx(plot, t0, t1, ee) - self._tx(plot, t0, t1, s)),
                        max(8, lane_h - 4),
                    ),
                    border_radius=3,
                )

    # final - draw method to render the timeline panel on the given surface and rectangle based on the execution log and optional time window
    def draw(self, surf, rect, log, t0=None, t1=None):
        if self.font is None:
            self.font = pygame.font.SysFont("monospace", 12)

        # background / panel frame
        bg = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        bg.fill((40, 40, 40, 120))
        surf.blit(bg, rect.topleft)

        # panel border and title
        pygame.draw.rect(surf, (90, 90, 95), rect, 1, border_radius=6)

        # title
        surf.blit(
            self.font.render("Timeline", True, (235, 235, 240)),
            (rect.x + 8, rect.y + 6),
        )

        entries = self._prepare_entries(log)

        if not entries:
            if t0 is None or t1 is None:
                t0, t1 = 0.0, 1.0
            visible = []
            names = []
        else:
            t0, t1 = self._compute_time_window(entries, t0, t1)
            # Keep the full time window, even when fast transitions exceed max_points.
            visible = self._filter_visible(entries, t0, t1)
            names = self._compute_names(visible) if visible else []

        plot, legend_x, lane_h = self._layout(rect, names)

        if t1 <= t0:
            t1 = t0 + 1.0

        # Always draw the time grid, even when there are no transition events yet. This provides a consistent time reference for when events do appear, and avoids a blank panel that might be confusing to users.
        self._draw_time_grid(surf, plot, t0, t1)

        if not visible:
            surf.blit(
                self.font.render("no transitions", True, (120, 120, 125)),
                (plot.left + 10, plot.top + 10),
            )
            return

        self._draw_entries(surf, visible, names, plot, legend_x, lane_h, t0, t1)
