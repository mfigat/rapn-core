from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from rapn.mc.result import MonteCarloExperimentResult
from rapn.mc.statistics import compute_basic_stats, compute_grouped_stats, compute_reported_stats


def _reported_value_keys(result) -> list[str]:
    keys = set()
    for run in result.runs:
        keys.update(run.reported_values.keys())
    return sorted(keys)


def _parameter_keys(result: MonteCarloExperimentResult) -> list[str]:
    keys: set[str] = set()
    for r in result.runs:
        keys.update(r.parameters.keys())
    return sorted(keys)


def save_summary_csv(result: MonteCarloExperimentResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    param_keys = _parameter_keys(result)

    reported_keys = _reported_value_keys(result)

    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        header = [
            "run_id",
            "seed",
            "status",
            "termination_reason",
            "requested_steps",
            "executed_steps",
            "final_time",
            "wall_time",
            *[f"param_{k}" for k in param_keys],
            *[f"report_{k}" for k in reported_keys],
        ]
        writer.writerow(header)

        for r in result.runs:
            writer.writerow(
                [
                    r.run_id,
                    r.seed,
                    r.status,
                    r.termination_reason,
                    r.requested_steps,
                    r.executed_steps,
                    r.final_time,
                    r.wall_time,
                    *[r.parameters.get(k, "") for k in param_keys],
                    *[r.reported_values.get(k, "") for k in reported_keys],
                ]
            )


def save_summary_json(result: MonteCarloExperimentResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump([asdict(r) for r in result.runs], f, indent=2)


def save_stats_json(result: MonteCarloExperimentResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data: dict[str, Any] = {
        "summary": compute_basic_stats(result),
        "groups": compute_grouped_stats(result),
        "reported_metrics_by_configuration": compute_reported_stats(result),
        "runtime_metadata": result.metadata,
    }
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def save_grouped_stats_csv(result: MonteCarloExperimentResult, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = compute_grouped_stats(result)
    if not rows:
        path.write_text("")
        return

    fieldnames = sorted({key for row in rows for key in row.keys()})
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
