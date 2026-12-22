"""Keep the complete scene and chart labels visible in smaller windows."""

import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
import pytest

from rapn.client.pygame_cli import _fit_window_size, _present_scene
from rapn.pygame.adapter import RAPNPygameAdapter
from rapn.pygame.config import load_scene_config
from rapn.pygame.renderer import Renderer
from rapn.pygame.widgets import LiveChart


@pytest.mark.parametrize("desktop", [(1366, 768), (1280, 720), (1920, 1080)])
def test_window_fits_desktop_with_decoration_margin(desktop):
    width, height = _fit_window_size((1280, 820), desktop)
    assert width <= desktop[0] - 40
    assert height <= desktop[1] - 100
    assert abs(width / height - 1280 / 820) < 0.003


def test_resizing_preserves_all_four_scene_corners():
    canvas = pygame.Surface((1280, 820))
    canvas.fill("white")
    colors = ["red", "green", "blue", "yellow"]
    for pos, color in zip([(0, 0), (1240, 0), (0, 780), (1240, 780)], colors, strict=True):
        pygame.draw.rect(canvas, color, (*pos, 40, 40))
    display = pygame.Surface((900, 600))
    _present_scene(canvas, display)
    for pos, color in zip([(10, 22), (889, 22), (10, 575), (889, 575)], colors, strict=True):
        assert tuple(c > 128 for c in display.get_at(pos)) == tuple(
            c > 128 for c in pygame.Color(color)
        )


def test_chart_legend_stays_inside_panel():
    pygame.font.init()
    surface = pygame.Surface((520, 300))
    surface.fill("magenta")
    chart = LiveChart(["cart_position", "cart_velocity", "a_very_long_resource_name"])
    chart.add(0, {k: -1234567 for k in chart.series})
    chart.draw(surface, pygame.Rect(10, 10, 470, 230), 0, 1)
    assert all(
        surface.get_at((x, y)) == pygame.Color("magenta")
        for x in range(480, 520)
        for y in range(300)
    )


def test_marking_starts_below_selected_parameter(monkeypatch):
    pygame.font.init()
    base = Path(__file__).resolve().parents[1]
    scene = load_scene_config(
        base / "examples/pygame/04_inverted_double_pendulum_supervisor/scene-balance.yaml"
    )
    scene.raw["_selected_parameter"] = scene.raw["parameter_controls"]["select"][0]
    renderer = Renderer(scene)
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    offsets = []
    monkeypatch.setattr(
        renderer, "_state_panel", lambda screen, adapter, top_offset: offsets.append(top_offset)
    )
    renderer.draw(pygame.Surface((1280, 820)), adapter, False)
    assert offsets[0] >= 10 + 6 * (renderer.font.get_height() + 6)


@pytest.mark.parametrize("rate", [50, 200])
@pytest.mark.parametrize("window", [60, 90])
def test_chart_keeps_whole_visible_history_at_high_sample_rates(rate, window):
    chart = LiveChart(["theta"], max_points=300, history_time_window=window)
    end = window + 20
    for step in range(end * rate + 1):
        chart.add(step / rate, {"theta": step / rate})
    points = chart._visible_points("theta", 20, end)
    assert points[0][0] == 20
    assert points[-1][0] == end
    assert len(points) == window * rate + 1
    assert len(chart.t) <= window * rate + 2
