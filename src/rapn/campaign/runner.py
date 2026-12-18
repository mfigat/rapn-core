from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from rapn.mc.runner import run_monte_carlo
from rapn.mc.statistics import compute_basic_stats

from .config import build_scenario_mc_config
from .html_report import generate_campaign_html


def _summary_row(name: str, stats: dict[str, Any], output_dir: Path) -> dict[str, Any]:
    return {
        "scenario": name,
        "total_runs": stats.get("total_runs", 0),
        **{
            key: stats.get(key, 0)
            for key in (
                "completed_runs",
                "failed_runs",
                "terminated_runs",
                "timeout_runs",
                "deadlock_runs",
                "unknown_runs",
            )
        },
        "terminated_rate": stats.get("terminated_rate", 0.0),
        "unknown_rate": stats.get("unknown_rate", 0.0),
        "success_rate": stats.get("success_rate", 0.0),
        "failure_rate": stats.get("failure_rate", 0.0),
        "timeout_rate": stats.get("timeout_rate", 0.0),
        "deadlock_rate": stats.get("deadlock_rate", 0.0),
        "mean_final_time": stats.get("mean_final_time", 0.0),
        "p95_final_time": stats.get("p95_final_time", 0.0),
        "mean_wall_time": stats.get("mean_wall_time", 0.0),
        "output_dir": str(output_dir),
    }


def save_campaign_summary(rows: list[dict[str, Any]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "campaign_summary.json"
    with json_path.open("w", encoding="utf-8") as handle:
        json.dump(rows, handle, indent=2, ensure_ascii=False)

    csv_path = output_dir / "campaign_summary.csv"
    fieldnames = list(rows[0].keys()) if rows else ["scenario"]
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    generate_campaign_html(rows, output_dir / "index.html")


def run_campaign(
    campaign: dict[str, Any],
    *,
    dry_run: bool = False,
) -> list[dict[str, Any]]:
    """Run all Monte Carlo scenarios defined by a normalized campaign config."""
    rows: list[dict[str, Any]] = []

    for scenario in campaign["scenarios"]:
        mc_config = build_scenario_mc_config(campaign, scenario)
        name = str(scenario["name"])

        print("=" * 72)
        print(f"Campaign scenario: {name}")
        print(f"Model: {mc_config['model']}")
        print(f"Output: {mc_config['output_dir']}")
        print("=" * 72)

        if dry_run:
            rows.append(
                {
                    "scenario": name,
                    "model": str(mc_config["model"]),
                    "output_dir": str(mc_config["output_dir"]),
                }
            )
            continue

        result = run_monte_carlo(mc_config)
        stats = compute_basic_stats(result)
        rows.append(_summary_row(name, stats, Path(mc_config["output_dir"])))

    if not dry_run:
        save_campaign_summary(rows, Path(campaign["output_dir"]))

    return rows
