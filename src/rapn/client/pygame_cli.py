from __future__ import annotations

import argparse
import time

import pygame

from ..pygame.adapter import RAPNPygameAdapter
from ..pygame.config import load_scene_config
from ..pygame.renderer import Renderer

MAX_EXECUTION_LOG = 1000
MAX_STEP_LOG = 1000


def _parameter_controls(scene):
    pc = scene.raw.get("parameter_controls", {})
    params = pc.get("select", [])
    selected_default = pc.get("selected_default")

    selected_index = 0
    for i, param in enumerate(params):
        if param.get("place") == selected_default:
            selected_index = i
            break

    return pc, params, selected_index


def _apply_param_delta(adapter, param, sign: float):
    place = param["place"]
    step = float(param.get("step", 1.0))
    old = float(adapter.marking.get(place, 0.0))
    new_value = old + sign * step
    if param.get("min") is not None:
        new_value = max(float(param["min"]), new_value)
    if param.get("max") is not None:
        new_value = min(float(param["max"]), new_value)

    adapter.set_marking_value(place, new_value)


def _fit_window_size(scene_size, desktop_size):
    """Leave room for window decorations and desktop panels."""
    width, height = scene_size
    available_w = max(1, desktop_size[0] - 40)
    available_h = max(1, desktop_size[1] - 100)
    scale = min(1.0, available_w / width, available_h / height)
    return max(1, int(width * scale)), max(1, int(height * scale))


def _present_scene(canvas, display):
    """Scale the complete logical scene into a resizable window without cropping."""
    width, height = display.get_size()
    scale = min(width / canvas.get_width(), height / canvas.get_height())
    size = (max(1, int(canvas.get_width() * scale)), max(1, int(canvas.get_height() * scale)))
    display.fill((20, 20, 24))
    rendered = canvas if size == canvas.get_size() else pygame.transform.smoothscale(canvas, size)
    display.blit(rendered, ((width - size[0]) // 2, (height - size[1]) // 2))


def main():
    p = argparse.ArgumentParser(prog="rapn-pygame")
    p.add_argument("scene")
    args = p.parse_args()

    scene = load_scene_config(args.scene)
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)

    pygame.init()
    scene_size = (scene.window.get("width", 1200), scene.window.get("height", 800))
    desktop_size = pygame.display.get_desktop_sizes()[0]
    display = pygame.display.set_mode(_fit_window_size(scene_size, desktop_size), pygame.RESIZABLE)
    screen = pygame.Surface(scene_size)
    pygame.display.set_caption(scene.window.get("title", "RAPN Pygame Viewer"))

    clock = pygame.time.Clock()
    renderer = Renderer(scene)
    renderer.sample(adapter.time, adapter.marking)

    running = scene.simulation.get("auto_start", False)
    alive = True
    acc = 0.0
    last = time.perf_counter()

    panels_activated = True

    controls = {str(c.get("key", "")).lower(): c for c in scene.controls if c.get("key")}

    param_cfg, params, selected_index = _parameter_controls(scene)

    increase_key = str(param_cfg.get("increase_key", "up")).lower()
    decrease_key = str(param_cfg.get("decrease_key", "down")).lower()
    next_key = str(param_cfg.get("next_key", "right")).lower()
    previous_key = str(param_cfg.get("previous_key", "left")).lower()

    simulation_speed = 1.0
    rate_started = time.perf_counter()
    rate_steps = adapter.step_count
    rate_sim_time = adapter.time

    while alive:
        now = time.perf_counter()
        acc += now - last
        last = now

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                alive = False

            elif ev.type == pygame.KEYDOWN:
                k = pygame.key.name(ev.key).lower()

                if k == "escape" or k == "q":
                    alive = False

                elif k == "space":
                    running = not running
                    acc = 0.0  # reset accumulated time when toggling pause to avoid large jumps
                    last = time.perf_counter()  # reset last time to now to avoid large jumps

                elif k == "s":
                    running = False
                    acc = 0.0
                    adapter.step()
                    renderer.sample(adapter.time, adapter.marking)

                elif k == "r":
                    running = False
                    acc = 0.0
                    last = time.perf_counter()
                    adapter.reset()
                    renderer = Renderer(scene)
                    renderer.sample(adapter.time, adapter.marking)

                elif k == "c":
                    scene.panels["show_chart"] = not scene.panels.get("show_chart", True)

                elif k == "t":
                    scene.panels["show_timeline"] = not scene.panels.get("show_timeline", True)

                elif k == "i":
                    scene.panels["show_info"] = not scene.panels.get("show_info", True)

                elif k == "m":
                    scene.panels["show_marking"] = not scene.panels.get("show_marking", True)

                elif k == "a":  # turn off/on all panels:
                    panels_activated = not panels_activated
                    for p in ["show_chart", "show_timeline", "show_info", "show_marking"]:
                        scene.panels[p] = panels_activated

                elif k == "h":
                    scene.panels["show_height_legend"] = not scene.panels.get(
                        "show_height_legend", True
                    )

                # speed up/down simulation by +/- keys
                elif k in ("+", "="):
                    simulation_speed = min(simulation_speed * 2.0, 128.0)

                elif k in ("-", "_"):
                    simulation_speed = max(simulation_speed / 2.0, 0.125)

                elif k == "0":
                    simulation_speed = 1.0

                # For scrolling through the marking if there are many places, we can use page up/down keys to scroll by a larger amount. The current scroll offset is stored in scene.raw["_marking_scroll"] and is used when rendering the marking panel to determine which places to show.
                elif k == "page down":
                    scene.raw["_marking_scroll"] = scene.raw.get("_marking_scroll", 0) + 5

                elif k == "page up":
                    scene.raw["_marking_scroll"] = max(0, scene.raw.get("_marking_scroll", 0) - 5)

                # parameter selection by number keys or custom keys
                elif params and any(str(p.get("key", "")).lower() == k for p in params):
                    for i, param in enumerate(params):
                        if str(param.get("key", "")).lower() == k:
                            selected_index = i
                            break

                # next/previous parameter by right/left or custom keys
                elif params and k == next_key:
                    selected_index = (selected_index + 1) % len(params)

                elif params and k == previous_key:
                    selected_index = (selected_index - 1) % len(params)

                # slider: up/down or left/right to increase/decrease value of selected parameter
                elif params and k == increase_key:
                    _apply_param_delta(adapter, params[selected_index], +1.0)
                    renderer.sample(adapter.time, adapter.marking)

                elif params and k == decrease_key:
                    _apply_param_delta(adapter, params[selected_index], -1.0)
                    renderer.sample(adapter.time, adapter.marking)

                elif k in controls:
                    adapter.apply_control(controls[k])
                    renderer.sample(adapter.time, adapter.marking)

        base_sps = scene.simulation.get("steps_per_second", 10)  # base steps per second from config
        period = 1.0 / max(1e-9, base_sps * simulation_speed)  # adjust period by simulation speed

        # This while loop allows to keep the simulation running at the specified steps per second, even if rendering or event processing takes some time. The acc variable accumulates the elapsed time, and we step the simulation as long as acc exceeds the period for one step. This way, if rendering is slow, we can catch up on simulation steps without being limited by the frame rate.
        step_budget_started = time.perf_counter()
        while running and acc >= period:
            if scene.simulation.get("stop_when_terminated", True) and adapter.terminated:
                running = False
                break

            if scene.simulation.get(
                "max_steps"
            ) is not None and adapter.step_count >= scene.simulation.get("max_steps"):
                running = False
                break

            adapter.step()
            adapter.trim_execution_log(
                MAX_EXECUTION_LOG,
                since=max(0.0, adapter.time - scene.simulation.get("history_time_window", 60.0)),
            )
            adapter.trim_step_log(MAX_STEP_LOG)
            renderer.sample(adapter.time, adapter.marking)
            acc -= period
            # Keep events responsive when simulation cannot keep up with requested speed.
            if time.perf_counter() - step_budget_started >= 0.03:
                acc = min(acc, period)
                break

        elapsed = time.perf_counter() - rate_started
        if elapsed >= 0.5:
            measured_sps = max(0, adapter.step_count - rate_steps) / elapsed
            self_rate = max(0, adapter.time - rate_sim_time) / elapsed
            scene.raw["_measured_sps"] = measured_sps
            scene.raw["_measured_realtime"] = self_rate
            scene.raw["_speed_limited"] = (
                running and measured_sps < base_sps * simulation_speed * 0.9
            )
            rate_started = time.perf_counter()
            rate_steps = adapter.step_count
            rate_sim_time = adapter.time

        # information for rendering parameter controls
        if params:
            scene.raw["_selected_parameter"] = params[selected_index]

        renderer.draw(
            screen,
            adapter,
            running,
            history_time_window=scene.simulation.get("history_time_window", 60.0),
            simulation_speed=simulation_speed,
        )
        _present_scene(screen, display)
        pygame.display.flip()

        # Limit GUI refresh rate (FPS) without affecting the simulation speed
        clock.tick(scene.window.get("fps", 30))

    pygame.quit()


if __name__ == "__main__":
    main()
