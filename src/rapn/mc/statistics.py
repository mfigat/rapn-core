from __future__ import annotations

import json
import warnings
from collections import defaultdict
from math import isfinite, sqrt
from statistics import mean, median, pstdev, stdev
from typing import Any

from rapn.mc.result import MonteCarloExperimentResult, MonteCarloRunResult


def _safe_mean(values: list[float]) -> float:
    return mean(values) if values else 0.0


def _quantile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    xs = sorted(values)
    idx = (len(xs) - 1) * q
    lo = int(idx)
    hi = min(lo + 1, len(xs) - 1)
    frac = idx - lo
    return xs[lo] * (1.0 - frac) + xs[hi] * frac


def _stats_for_runs(runs: list[MonteCarloRunResult]) -> dict[str, Any]:
    total = len(runs)
    completed = [r for r in runs if r.status == "completed"]
    failed = [r for r in runs if r.status == "failed"]
    timeout = [r for r in runs if r.status == "timeout"]
    deadlock = [r for r in runs if r.status == "deadlock"]

    terminated = [r for r in runs if r.status == "terminated"]

    unknown = [
        r
        for r in runs
        if r.status not in {"completed", "failed", "terminated", "timeout", "deadlock"}
    ]

    if unknown:
        warnings.warn(
            "Unrecognized Monte Carlo statuses are reported as unknown: "
            + ", ".join(sorted({r.status for r in unknown})),
            UserWarning,
            stacklevel=2,
        )

    final_times = [float(r.final_time) for r in runs]
    wall_times = [float(r.wall_time) for r in runs]
    steps = [float(r.executed_steps) for r in runs]

    stats = {
        "total_runs": total,
        "completed_runs": len(completed),
        "failed_runs": len(failed),
        "timeout_runs": len(timeout),
        "deadlock_runs": len(deadlock),
        "terminated_runs": len(terminated),
        "unknown_runs": len(unknown),
        "success_rate": len(completed) / total if total else 0.0,
        "failure_rate": len(failed) / total if total else 0.0,
        "timeout_rate": len(timeout) / total if total else 0.0,
        "deadlock_rate": len(deadlock) / total if total else 0.0,
        "terminated_rate": len(terminated) / total if total else 0.0,
        "unknown_rate": len(unknown) / total if total else 0.0,
        "mean_final_time": _safe_mean(final_times),
        "median_final_time": median(final_times) if final_times else 0.0,
        "p05_final_time": _quantile(final_times, 0.05),
        "p95_final_time": _quantile(final_times, 0.95),
        "std_final_time": pstdev(final_times) if len(final_times) > 1 else 0.0,
        "mean_wall_time": _safe_mean(wall_times),
        "mean_executed_steps": _safe_mean(steps),
    }

    configurations = {json.dumps(r.parameters, sort_keys=True) for r in runs}
    # Binomial intervals require repetitions of the same configuration.
    eligible = total > 0 and len(configurations) == 1
    stats["configuration_count"] = len(configurations)
    stats["rate_ci_method"] = (
        "Wilson 95% pointwise" if eligible else "not applicable: empty or mixed configurations"
    )
    for name, subset in [
        ("success", completed),
        ("failure", failed),
        ("timeout", timeout),
        ("deadlock", deadlock),
        ("terminated", terminated),
    ]:
        low, high = wilson_interval(len(subset), total) if eligible else (None, None)
        stats[f"{name}_ci95_low"] = low
        stats[f"{name}_ci95_high"] = high
    stats.update(
        median_wall_time=median(wall_times) if total else None,
        p95_wall_time=_quantile(wall_times, 0.95) if total else None,
        sample_std_wall_time=stdev(wall_times) if total > 1 else None,
        sum_worker_wall_time=sum(wall_times),
        sample_std_final_time=stdev(final_times) if total > 1 else None,
        mean_successful_final_time=mean(r.final_time for r in completed) if completed else None,
        median_successful_final_time=median(r.final_time for r in completed) if completed else None,
        p95_successful_final_time=_quantile([r.final_time for r in completed], 0.95)
        if completed
        else None,
    )
    return stats


def wilson_interval(successes: int, total: int) -> tuple[float | None, float | None]:
    """Two-sided, pointwise 95% Wilson interval for independent Bernoulli trials."""
    if total < 0 or not 0 <= successes <= total:
        raise ValueError("Expected 0 <= successes <= total")
    if total == 0:
        return None, None
    z = 1.959963984540054
    p = successes / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    half = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denominator
    return (
        0.0 if successes == 0 else max(0.0, center - half),
        1.0 if successes == total else min(1.0, center + half),
    )


def compute_reported_stats(result: MonteCarloExperimentResult) -> list[dict[str, Any]]:
    """Numeric mission metrics per exact configuration; missing values are excluded."""
    groups = defaultdict(list)
    for run in result.runs:
        groups[json.dumps(run.parameters, sort_keys=True)].append(run)
    rows = []
    for config, runs in groups.items():
        for key in sorted({k for r in runs for k in r.reported_values}):
            values = []
            for run in runs:
                try:
                    value = float(run.reported_values.get(key))
                except (TypeError, ValueError):
                    continue
                if isfinite(value):
                    values.append(value)
            if not values:
                continue
            rows.append(
                dict(
                    parameters=json.loads(config),
                    metric=key,
                    n=len(values),
                    missing_runs=len(runs) - len(values),
                    mean=mean(values),
                    sample_std=stdev(values) if len(values) > 1 else None,
                    median=median(values),
                    p05=_quantile(values, 0.05),
                    p95=_quantile(values, 0.95),
                    min=min(values),
                    max=max(values),
                )
            )
    return rows


def compute_basic_stats(result: MonteCarloExperimentResult) -> dict[str, Any]:
    return _stats_for_runs(result.runs)


def compute_grouped_stats(result: MonteCarloExperimentResult) -> list[dict[str, Any]]:
    groups: dict[tuple[tuple[str, str], ...], list[MonteCarloRunResult]] = defaultdict(list)

    for run in result.runs:
        key = tuple(sorted((str(k), str(v)) for k, v in run.parameters.items()))
        groups[key].append(run)

    rows: list[dict[str, Any]] = []
    for key, runs in groups.items():
        row: dict[str, Any] = {k: v for k, v in key}
        row.update(_stats_for_runs(runs))
        rows.append(row)

    return rows
