"""Replay a saved trace; optional dependencies are loaded only after validation."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from rapn.visualization.replay import load_replay


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Animate an existing full RAPN JSON trace without simulation."
    )
    parser.add_argument("model", type=Path)
    parser.add_argument("--trace", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--watch", action="append", default=[], help="Marking field to display (repeatable)"
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Model time units per video second; independent of delta_t",
    )
    parser.add_argument("--fps", type=int, default=30, help="Video frames per second")
    args = parser.parse_args(argv)
    if not math.isfinite(args.speed) or args.speed <= 0 or not 1 <= args.fps <= 120:
        parser.error("--speed must be positive and finite; --fps must be 1–120")
    if args.output.suffix.lower() != ".mp4":
        parser.error("--output must end in .mp4")
    if args.output.resolve() in {args.model.resolve(), args.trace.resolve()}:
        parser.error("Output must differ from inputs")
    try:
        replay = load_replay(args.model, args.trace)
        for warning in replay.warnings:
            print(f"Note: {warning}", file=sys.stderr)
        from rapn.visualization.manim_renderer import render

        render(replay, args.output, watch=args.watch, speed=args.speed, fps=args.fps)
    except Exception as exc:
        print(f"rapn-animate: {exc}", file=sys.stderr)
        return 1
    print(f"Created {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
