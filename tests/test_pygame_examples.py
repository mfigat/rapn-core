"""Exercise all scene renderers using SDL's headless display backend."""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from rapn.pygame.adapter import RAPNPygameAdapter
from rapn.pygame.config import load_scene_config

SCENES = sorted((Path(__file__).resolve().parents[1] / "examples" / "pygame").rglob("scene*.yaml"))


@pytest.fixture
def pygame_display(monkeypatch):
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    import pygame

    pygame.init()
    yield pygame
    pygame.quit()


@pytest.mark.parametrize("path", SCENES, ids=lambda p: p.parent.name + "/" + p.name)
def test_scene_steps_renders_controls_and_resets(path, pygame_display):
    from rapn.pygame.renderer import Renderer

    scene = load_scene_config(path)
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    initial = adapter.marking
    screen = pygame_display.display.set_mode(
        (scene.window.get("width", 1200), scene.window.get("height", 800))
    )
    renderer = Renderer(scene)
    renderer.sample(adapter.time, adapter.marking)
    renderer.draw(screen, adapter, running=False)
    for _ in range(20):
        adapter.step()
        renderer.sample(adapter.time, adapter.marking)
    assert adapter.time > 0
    assert all(math.isfinite(float(value)) for value in adapter.marking.values())
    renderer.draw(screen, adapter, running=True)
    # A rendered scene contains geometry and text, rather than a blank canvas.
    assert len(set(pygame_display.image.tobytes(screen, "RGB"))) > 8
    for control in scene.controls:
        adapter.apply_control(control)
        renderer.draw(screen, adapter, running=False)
    adapter.reset()
    assert adapter.marking == initial
    assert adapter.step_count == 0
    assert adapter.time == 0
    Renderer(scene).draw(screen, adapter, running=False)


def test_pygame_cli_handles_keyboard_and_exit(pygame_display, monkeypatch):
    from rapn.client import pygame_cli

    scene = next(p for p in SCENES if p.parent.name == "02_mass_spring_damper")
    adapters = []

    def make_adapter(*args, **kwargs):
        adapter = RAPNPygameAdapter(*args, **kwargs)
        adapters.append(adapter)
        return adapter

    monkeypatch.setattr(pygame_cli, "RAPNPygameAdapter", make_adapter)
    monkeypatch.setattr("sys.argv", ["rapn-pygame", str(scene)])
    keys = [
        "s",
        "r",
        "s",
        "c",
        "t",
        "i",
        "m",
        "a",
        "a",
        "h",
        "=",
        "-",
        "0",
        "page down",
        "page up",
        "right",
        "up",
        "down",
        "left",
        "1",
        "q",
    ]
    events = [
        pygame_display.event.Event(pygame_display.KEYDOWN, key=pygame_display.key.key_code(k))
        for k in keys
    ]
    batches = iter([[event] for event in events])
    monkeypatch.setattr(pygame_display.event, "get", lambda: next(batches))
    pygame_cli.main()
    assert adapters[0].step_count == 1
    assert adapters[0].time > 0
