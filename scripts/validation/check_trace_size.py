#!/usr/bin/env python3
from __future__ import annotations

import argparse
import tempfile
import time
from pathlib import Path

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation


def directory_size(path: Path) -> int:
    return sum(file.stat().st_size for file in path.rglob("*") if file.is_file())


def format_bytes(value: int) -> str:
    units = ["B", "KiB", "MiB", "GiB"]
    size = float(value)
    for unit in units:
        if size < 1024 or unit == units[-1]:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{value} B"


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    default_model = (
        repo_root
        / "src"
        / "rapn"
        / "templates"
        / "05_advanced"
        / "03_multi_robot_charging_two_A_one_B"
        / "main.yaml"
    )

    parser = argparse.ArgumentParser(
        description="Run a long three-robot RAPN simulation and check compact trace size."
    )
    parser.add_argument("--model", type=Path, default=default_model)
    parser.add_argument("--steps", type=int, default=10_000)
    parser.add_argument("--step-log-interval", type=int, default=10)
    parser.add_argument("--max-mib", type=float, default=3.0)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()

    if args.steps < 1:
        parser.error("--steps must be >= 1")
    if args.step_log_interval < 1:
        parser.error("--step-log-interval must be >= 1")
    if args.max_mib <= 0:
        parser.error("--max-mib must be > 0")

    sim = build_simulator_from_yaml(args.model)
    sim.configure_trace(
        step_log_interval=args.step_log_interval,
        record_execution_markings=False,
        record_blocked_transitions=False,
        record_failed_transitions=True,
    )
    sim.log_current_step_state()

    start = time.perf_counter()
    run_simulation(sim, steps=args.steps)
    wall = time.perf_counter() - start

    temp_context = None
    if args.output_dir is None:
        temp_context = tempfile.TemporaryDirectory(prefix="rapn_trace_check_")
        output_dir = Path(temp_context.name)
    else:
        output_dir = args.output_dir.resolve()
        output_dir.mkdir(parents=True, exist_ok=True)

    sim.save_trace_data(output_dir)
    total = directory_size(output_dir)
    threshold = int(args.max_mib * 1024 * 1024)

    print("RAPN compact-trace scalability check")
    print(f"  model:              {args.model}")
    print(f"  executed steps:     {sim.step_index}")
    print(f"  wall time:          {wall:.3f} s")
    print(f"  step-log entries:   {len(sim._trace.step_log)}")
    print(f"  execution entries:  {len(sim._trace.transition_execution_log)}")
    print(f"  blocked entries:    {len(sim._trace.blocked_transitions_log)}")
    print(f"  generated size:     {format_bytes(total)}")
    print(f"  allowed size:       {format_bytes(threshold)}")
    print(f"  trace.json present: {(output_dir / 'trace.json').exists()}")

    for file in sorted(output_dir.glob("*")):
        if file.is_file():
            print(f"    {file.name:36s} {format_bytes(file.stat().st_size)}")

    passed = total < threshold and not (output_dir / "trace.json").exists()
    print(f"  result:             {'PASS' if passed else 'FAIL'}")

    if temp_context is not None:
        temp_context.cleanup()

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
