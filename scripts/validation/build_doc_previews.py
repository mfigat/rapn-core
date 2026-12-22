#!/usr/bin/env python3
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

parser = argparse.ArgumentParser(
    description="Build documentation GIFs from retained recordings and report screenshots. Requires FFmpeg and Pillow."
)
parser.add_argument("--experiments-repo", type=Path, required=True)
parser.add_argument("--media-repo", type=Path, required=True)
parser.add_argument("--output-dir", type=Path, required=True)
args = parser.parse_args()
repo = Path(__file__).resolve().parents[2]
out = args.output_dir
out.mkdir(parents=True, exist_ok=True)
legacy = args.experiments_repo / "results/media/legacy_videos/11_06_2026"
media = args.media_repo / "01-discover-rapn/01-will-your-robot-complete-its-mission"
records = []


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


for name, source, duration, width in [
    ("msr-one-rover", legacy / "scenario_s8.webm", 12, 480),
    ("msr-two-rovers", legacy / "scenario_s9.webm", 12, 480),
    ("msr-three-rovers", legacy / "scenario_s10_32.webm", 12, 480),
    ("mission-replay", media / "clips/mission-replay-v1.mp4", 10, 960),
    ("battery-replay", media / "clips/battery-replay-v1.mp4", 17.2, 960),
]:
    target = out / (name + ".gif")
    filt = f"fps=10,scale={width}:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=3"
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(source),
            "-t",
            str(duration),
            "-filter_complex",
            filt,
            "-loop",
            "0",
            str(target),
        ],
        check=True,
    )
    with Image.open(target) as im:
        im.seek(min(20, im.n_frames - 1))
        im.convert("RGB").save(out / (name + ".png"))
    records.append(
        {
            "asset": target.name,
            "source_repository": "rapn-experiments"
            if source.is_relative_to(legacy)
            else "rapn-media",
            "source_path": str(
                source.relative_to(
                    source.parents[4] if source.is_relative_to(legacy) else media.parent.parent
                )
            ),
            "source_sha256": sha(source),
            "start_seconds": 0,
            "duration_seconds": duration,
            "fps": 10,
            "width": width,
            "playback": "Original recording speed retained. No resimulation or time alignment.",
        }
    )
    print(name, target.stat().st_size, flush=True)
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)


def slide(path, box, title):
    im = Image.open(path).convert("RGB").crop(box)
    im.thumbnail((936, 496), Image.Resampling.LANCZOS)
    frame = Image.new("RGB", (960, 600), "white")
    d = ImageDraw.Draw(frame)
    d.rectangle((0, 0, 960, 56), fill="#132d3a")
    d.text((20, 15), title, font=font, fill="white")
    frame.paste(im, ((960 - im.width) // 2, 66 + (496 - im.height) // 2))
    d.text(
        (20, 576),
        "Captured report screenshots. Open the HTML report to explore.",
        font=small,
        fill="#536872",
    )
    return frame


assets = repo / "docs/assets/tutorials"
sets = {
    "mc-report-tour": [
        (assets / "mc-report.png", (0, 0, 1440, 535), "1 / 3   Summary: 60 executions"),
        (assets / "mc-report.png", (18, 800, 960, 1100), "2 / 3   Outcomes and final times"),
        (assets / "mc-report.png", (952, 800, 1440, 1100), "3 / 3   Compare transition durations"),
    ],
    "campaign-report-tour": [
        (assets / "campaign-report.png", (0, 0, 1600, 478), "1 / 3   Compare two architectures"),
        (
            assets / "campaign-scenario-report.png",
            (0, 0, 1440, 535),
            "2 / 3   Inspect one scenario: 80 executions",
        ),
        (
            assets / "campaign-scenario-report.png",
            (15, 698, 1425, 1100),
            "3 / 3   Inspect mission metrics and plots",
        ),
    ],
}
for name, specs in sets.items():
    frames = [slide(*s) for s in specs]
    frames[0].save(out / (name + ".png"))
    frames[0].save(
        out / (name + ".gif"),
        save_all=True,
        append_images=frames[1:],
        duration=4500,
        loop=0,
        optimize=True,
    )
    records.append(
        {
            "asset": name + ".gif",
            "type": "Slideshow of existing, unmodified report screenshot crops. This is not a live interaction recording.",
            "duration_seconds": 13.5,
            "frames": [
                {
                    "source_path": str(p.relative_to(repo)),
                    "source_sha256": sha(p),
                    "crop": box,
                    "caption": title,
                }
                for p, box, title in specs
            ],
        }
    )
for r in records:
    r["asset_sha256"] = sha(out / r["asset"])
(out / "sources.json").write_text(json.dumps(records, indent=2) + "\n")
