from __future__ import annotations

import argparse
import re
from pathlib import Path

from rapn.mc.config import load_mc_config
from rapn.mc.runner import run_monte_carlo
from rapn.mc.statistics import compute_basic_stats


def _parse_workers(value: str) -> int | str:
    value = value.strip().lower()
    if re.fullmatch(r"[1-9][0-9]*", value):
        return int(value)
    if re.fullmatch(r"auto(?:-[0-9]+)?", value):
        return value
    raise argparse.ArgumentTypeError("workers must be a positive integer, auto, or auto-N")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="rapn-mc",
        description="Run Monte Carlo simulations for a RAPN model.",
    )
    parser.add_argument("--config", required=True, help="Path to Monte Carlo YAML config.")
    parser.add_argument("--output-dir", help="Override output directory from config.")
    parser.add_argument(
        "--runs", type=int, help="Override number of repeated runs per parameter set."
    )
    parser.add_argument("--steps", type=int, help="Override simulation step limit.")
    parser.add_argument("--seed", type=int, help="Base random seed for reproducible experiments.")
    parser.add_argument(
        "--workers",
        type=_parse_workers,
        help="Override workers from YAML: a positive integer, auto, or auto-N.",
    )

    parser.add_argument(
        "--html", action=argparse.BooleanOptionalAction, default=True, help="Generate HTML report."
    )

    parser.add_argument(
        "--plots", action="store_true", help="Generate plot images for MC analysis."
    )
    parser.add_argument(
        "--no-analysis",
        action="store_true",
        help="Skip parameter_effects.csv and plot artifact generation.",
    )
    parser.add_argument(
        "--html-live",
        type=int,
        help="Regenerate and auto-refresh HTML report every N seconds.",
    )
    args = parser.parse_args()

    config = load_mc_config(args.config)

    if args.output_dir:
        config["output_dir"] = args.output_dir
    if args.runs is not None:
        config["runs"] = args.runs
    if args.steps is not None:
        config["steps"] = args.steps
    if args.seed is not None:
        config["seed"] = args.seed
    if args.workers is not None:
        config["workers"] = args.workers

    report_cfg = config.setdefault("report", {})

    report_cfg["html"] = args.html

    # if args.html:
    #     report_cfg["html"] = True
    if args.plots:
        report_cfg["plots"] = True
    if args.no_analysis:
        report_cfg["analysis"] = False
        report_cfg["plots"] = False
        report_cfg["html"] = False

    # if args.html_live is not None:
    #     config.setdefault("report", {})["html"] = True
    #     config.setdefault("report", {})["html_live"] = args.html_live

    if args.html_live is not None:
        report_cfg["html"] = True
        report_cfg["html_live"] = args.html_live

    result = run_monte_carlo(config)
    stats = compute_basic_stats(result)
    output_dir = Path(config["output_dir"]).resolve()

    print("\n[MC] Summary")
    print(f"Runs:             {stats['total_runs']}")
    print(f"Success rate:     {stats['success_rate']:.3f}")
    print(f"Failure rate:     {stats['failure_rate']:.3f}")
    print(f"Timeout rate:     {stats['timeout_rate']:.3f}")
    print(f"Deadlock rate:    {stats['deadlock_rate']:.3f}")
    print(f"Mean final time:  {stats['mean_final_time']:.6f}")
    print(f"P95 final time:   {stats['p95_final_time']:.6f}")
    print(f"Mean wall time:   {stats['mean_wall_time']:.6f} s")
    print(f"Output dir:       {output_dir}")

    if (
        report_cfg.get("analysis", True)
        or report_cfg.get("plots", False)
        or report_cfg.get("html", False)
    ):
        print(f"Analysis CSV:     {output_dir / 'parameter_effects.csv'}")
    if report_cfg.get("html", False):
        print(f"HTML report:      {output_dir / 'report.html'}")


if __name__ == "__main__":
    main()
