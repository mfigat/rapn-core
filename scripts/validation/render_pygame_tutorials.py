"""Render current T6 figures and robot animations from the maintained examples."""

from __future__ import annotations

import argparse
import importlib.util
import os
import tempfile
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "rapn-matplotlib"))

import pygame
from PIL import Image, ImageDraw, ImageFont

from rapn.pygame.adapter import RAPNPygameAdapter
from rapn.pygame.config import load_scene_config
from rapn.pygame.renderer import Renderer

ROOT = Path(__file__).resolve().parents[2]


def load(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def frame(surface):
    return Image.frombytes("RGB", surface.get_size(), pygame.image.tobytes(surface, "RGB"))


def montage(items, path):
    width, height = items[0][1].size
    canvas = Image.new("RGB", (width * len(items), height + 45), "#191a1e")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("DejaVuSans.ttf", 24)
    for i, (label, im) in enumerate(items):
        canvas.paste(im, (width * i, 45))
        draw.text((width * i + 12, 8), label, font=font, fill="white")
    canvas.thumbnail((1500, 900))
    canvas.save(path)


def render_rover(output, screen, temporary):
    target = temporary / "mission"
    load(ROOT / "examples/mission_lab/prepare.py").prepare(target)
    scene = load_scene_config(target / "scene.yaml")
    objects = {o["id"]: o for o in scene.objects}
    rover = objects["rover"]
    base = [objects["base"]["x"], objects["base"]["y"]]
    sample = [objects["sample"]["x"], objects["sample"]["y"]]
    assert rover["transition_motion"]["Drive"] == {"from": base, "to": sample}
    assert rover["transition_motion"]["Return"] == {"from": sample, "to": base}
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    renderer = Renderer(scene)
    frames = []
    for i in range(1601):
        renderer.sample(adapter.time, adapter.marking)
        if i % 5 == 0:
            renderer.draw(screen, adapter, running=True)
            frames.append(
                frame(screen)
                .resize((960, 615))
                .convert("P", palette=Image.Palette.ADAPTIVE, colors=96)
            )
        adapter.step()
    frames[0].save(
        output / "sample-mission.gif", save_all=True, append_images=frames[1:], duration=100, loop=0
    )


def render_double(output, screen, *, swingup=False, feedback=False):
    swingup = swingup or feedback
    scene = load_scene_config(
        ROOT
        / "examples/pygame/04_inverted_double_pendulum_supervisor"
        / (
            "scene-feedback.yaml"
            if feedback
            else "scene-swingup.yaml"
            if swingup
            else "scene-balance.yaml"
        )
    )
    adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
    renderer = Renderer(scene)
    frames = []
    for i in range(6401 if feedback else 6001 if swingup else 4001):
        if feedback and i == 600:
            adapter.apply_control(next(c for c in scene.controls if c["key"] == "l"))
        if i == (4000 if swingup else 1600):
            if feedback:
                assert adapter.marking["Balanced"]
                adapter.set_marking_value("push_strength", 20)
            adapter.apply_control(next(c for c in scene.controls if c["key"] == "l"))
        if not feedback and i == (4800 if swingup else 2400):
            adapter.set_marking_value("cart_target", 0.3)
        if i % 20 == 0:
            renderer.sample(adapter.time, adapter.marking)
            renderer.draw(screen, adapter, running=True)
            frames.append(
                frame(screen)
                .resize((960, 615))
                .convert("P", palette=Image.Palette.ADAPTIVE, colors=96)
            )
        adapter.step()
    frames[0].save(
        output
        / (
            "double-feedback.gif"
            if feedback
            else "double-swingup.gif"
            if swingup
            else "double-balance.gif"
        ),
        save_all=True,
        append_images=frames[1:],
        duration=100,
        loop=0,
    )

    if swingup:
        name = "double-feedback" if feedback else "double-swingup"
        frames[0].convert("RGB").save(output / (name + "-poster.png"))
    assert not adapter.marking["Failed"]
    assert max(abs(adapter.marking[k]) for k in ("theta1", "theta2")) < 0.05
    if feedback:
        assert adapter.marking["Balanced"]


def render(output):
    output.mkdir(parents=True, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((1280, 820))
    with tempfile.TemporaryDirectory(prefix="rapn-tutorials-") as tmp:
        temporary = Path(tmp)
        populations = []
        for count in (5, 10, 20):
            target = temporary / f"robots-{count}"
            load(ROOT / "examples/pygame/05_bouncing_robots/prepare.py").prepare(target, count, 42)
            scene = load_scene_config(target / "scene.yaml")
            adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
            renderer = Renderer(scene)
            frames = []
            for i in range(161 if count != 10 else 1):
                renderer.sample(adapter.time, adapter.marking)
                if i % 2 == 0:
                    renderer.draw(screen, adapter, running=True)
                    im = frame(screen)
                    if i == 0:
                        scene.panels.update(show_marking=False, show_info=False)
                        renderer.draw(screen, adapter, running=True)
                        clean = frame(screen)
                        scene.panels.update(show_marking=True, show_info=True)
                        populations.append(
                            (f"{count} robots | radius 14", clean.crop((30, 210, 730, 780)))
                        )
                    frames.append(
                        im.resize((960, 615)).convert(
                            "P", palette=Image.Palette.ADAPTIVE, colors=96
                        )
                    )
                adapter.step()
            if count != 10:
                name = "robots.gif" if count == 5 else "robots-20.gif"
                frames[0].save(
                    output / name, save_all=True, append_images=frames[1:], duration=100, loop=0
                )
        montage(populations, output / "robots-populations.png")

        scene = load_scene_config(
            ROOT / "examples/pygame/03_inverted_single_pendulum_supervisor/scene.yaml"
        )
        scene.panels.update(show_marking=False, show_info=False)
        scene.objects = [o for o in scene.objects if o.get("id") != "mode"]
        adapter = RAPNPygameAdapter(scene.model, simulation=scene.simulation)
        renderer = Renderer(scene)
        stages = []
        for i in range(1001):
            renderer.sample(adapter.time, adapter.marking)
            if i in (0, 75, 1000):
                renderer.draw(screen, adapter, running=True)
                stages.append(
                    (
                        f"{adapter.time:.1f} s | "
                        + ("start" if i == 0 else "swing-up" if i == 75 else "holding upright"),
                        frame(screen).crop((70, 190, 780, 650)),
                    )
                )
            adapter.step()
        montage(stages, output / "cart-stages.png")

        render_rover(output, screen, temporary)
        render_double(output, screen)
        render_double(output, screen, swingup=True)
        render_double(output, screen, feedback=True)
    pygame.quit()

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle

    fig, ax = plt.subplots(figsize=(8, 3.8))
    ax.axvline(100, color="#243447", lw=6)
    ax.add_patch(Circle((86, 45), 14, color="#3a92c9", alpha=0.9))
    ax.plot(86, 45, "ko", markersize=4)
    ax.annotate("", xy=(100, 45), xytext=(86, 45), arrowprops={"arrowstyle": "<->"})
    ax.text(93, 48, "r", ha="center", fontsize=13)
    ax.text(105, 65, "wall", ha="center")
    ax.text(78, 24, "center = wall − r", ha="center", fontsize=11)
    ax.annotate("", xy=(92, 63), xytext=(62, 63), arrowprops={"arrowstyle": "->"})
    ax.text(77, 67, "before contact", ha="center")
    ax.annotate("", xy=(62, 15), xytext=(92, 15), arrowprops={"arrowstyle": "->"})
    ax.text(77, 8, "after reflection", ha="center")
    ax.set(xlim=(50, 112), ylim=(6, 74), aspect="equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(output / "robot-wall-contact.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/assets/tutorials")
    render(parser.parse_args().output)
