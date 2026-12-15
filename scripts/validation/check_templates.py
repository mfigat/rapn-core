#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import io
from pathlib import Path

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation
from rapn.template_loader import get_template_path, list_templates


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Load and execute every built-in RAPN template for a short smoke run."
    )
    parser.add_argument("--steps", type=int, default=20)
    args = parser.parse_args()

    if args.steps < 1:
        parser.error("--steps must be >= 1")

    names = list_templates()
    failures: list[tuple[str, str]] = []

    print(f"Checking {len(names)} built-in RAPN templates ({args.steps} steps max each)")

    for name in names:
        try:
            path: Path = Path(str(get_template_path(name)))
            simulator = build_simulator_from_yaml(path)
            simulator.record_trace = False
            # Some stochastic tutorial models intentionally print failure events.
            # Keep the release check concise while still exercising the engine.
            with contextlib.redirect_stdout(io.StringIO()):
                run_simulation(simulator, steps=args.steps)
            print(f"  PASS  {name}")
        except Exception as exc:  # pragma: no cover - exercised on release failures
            failures.append((name, f"{type(exc).__name__}: {exc}"))
            print(f"  FAIL  {name}: {type(exc).__name__}: {exc}")

    if failures:
        print(f"Template check: FAIL ({len(failures)}/{len(names)} failed)")
        return 1

    print(f"Template check: PASS ({len(names)}/{len(names)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
