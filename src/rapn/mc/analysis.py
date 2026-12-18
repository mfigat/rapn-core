from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from rapn.mc.result import MonteCarloExperimentResult
from rapn.mc.statistics import _stats_for_runs


def parameter_names(result: MonteCarloExperimentResult) -> list[str]:
    names: set[str] = set()
    for run in result.runs:
        names.update(run.parameters.keys())
    return sorted(names)


def _value_key(value: Any) -> tuple[int, Any]:
    """Sort numeric-looking values numerically and everything else lexicographically."""
    try:
        return (0, float(value))
    except (TypeError, ValueError):
        return (1, str(value))


def compute_parameter_effects(result: MonteCarloExperimentResult) -> list[dict[str, Any]]:
    """Aggregate MC statistics for each parameter independently.

    This answers: what happens to success/failure/time when only one sampled
    parameter value is considered, marginalizing over all other parameters.
    """
    rows: list[dict[str, Any]] = []
    for name in parameter_names(result):
        values = sorted({run.parameters.get(name) for run in result.runs}, key=_value_key)
        for value in values:
            runs = [run for run in result.runs if run.parameters.get(name) == value]
            stats = _stats_for_runs(runs)
            rows.append({"parameter": name, "value": value, **stats})
    return rows


def save_parameter_effects_csv(result: MonteCarloExperimentResult, path: Path) -> None:
    rows = compute_parameter_effects(result)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return

    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _plot_success_by_parameter(result: MonteCarloExperimentResult, output_dir: Path) -> list[Path]:
    try:
        import matplotlib.pyplot as plt
    except Exception:
        return []

    paths: list[Path] = []
    effects = compute_parameter_effects(result)
    output_dir.mkdir(parents=True, exist_ok=True)

    for name in parameter_names(result):
        rows = [row for row in effects if row["parameter"] == name]
        rows.sort(key=lambda row: _value_key(row["value"]))
        if not rows:
            continue

        labels = [str(row["value"]) for row in rows]
        success = [float(row["success_rate"]) for row in rows]

        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar(labels, success)
        ax.set_ylim(0.0, 1.0)
        ax.set_xlabel(name)
        ax.set_ylabel("Success rate")
        ax.set_title(f"Success rate vs {name}")
        fig.tight_layout()

        path = output_dir / f"success_rate_by_{name}.png"
        fig.savefig(path, dpi=160)
        plt.close(fig)
        paths.append(path)

        fig, ax = plt.subplots(figsize=(7, 4))
        bottom = [0.0] * len(rows)
        for status, key in [
            ("completed", "success"),
            ("failed", "failure"),
            ("terminated", "terminated"),
            ("timeout", "timeout"),
            ("deadlock", "deadlock"),
            ("unknown", "unknown"),
        ]:
            rates = [float(row[f"{key}_rate"]) for row in rows]
            ax.bar(labels, rates, bottom=bottom, label=status)
            bottom = [a + b for a, b in zip(bottom, rates, strict=True)]
        ax.set_ylim(0.0, 1.0)
        ax.set_xlabel(name)
        ax.set_ylabel("Fraction of runs")
        ax.set_title(f"Outcomes vs {name}")
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.22), ncol=3, fontsize="small")
        fig.tight_layout()
        path = output_dir / f"status_rates_by_{name}.png"
        fig.savefig(path, dpi=160)
        plt.close(fig)
        paths.append(path)

    return paths


def _plot_final_time_histogram(result: MonteCarloExperimentResult, output_dir: Path) -> list[Path]:
    try:
        import matplotlib.pyplot as plt
    except Exception:
        return []

    output_dir.mkdir(parents=True, exist_ok=True)
    values = [float(run.final_time) for run in result.runs]
    if not values:
        return []

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(values, bins="auto")
    ax.set_xlabel("Final time")
    ax.set_ylabel("Number of runs")
    ax.set_title("Final time distribution")
    fig.tight_layout()

    path = output_dir / "final_time_histogram.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return [path]


def _plot_status_counts(result: MonteCarloExperimentResult, output_dir: Path) -> list[Path]:
    try:
        import matplotlib.pyplot as plt
    except Exception:
        return []

    output_dir.mkdir(parents=True, exist_ok=True)
    statuses = sorted({run.status for run in result.runs})
    counts = [sum(1 for run in result.runs if run.status == status) for status in statuses]
    if not statuses:
        return []

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(statuses, counts)
    ax.set_xlabel("Status")
    ax.set_ylabel("Number of runs")
    ax.set_title("Run status distribution")
    fig.tight_layout()

    path = output_dir / "status_counts.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return [path]


def _plot_pairwise_heatmaps(result: MonteCarloExperimentResult, output_dir: Path) -> list[Path]:
    try:
        import matplotlib.pyplot as plt
    except Exception:
        return []

    names = parameter_names(result)
    if len(names) < 2:
        return []

    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []

    for i, x_name in enumerate(names):
        for y_name in names[i + 1 :]:
            x_values = sorted({run.parameters.get(x_name) for run in result.runs}, key=_value_key)
            y_values = sorted({run.parameters.get(y_name) for run in result.runs}, key=_value_key)
            if not x_values or not y_values:
                continue

            matrix: list[list[float]] = []
            for y in y_values:
                row: list[float] = []
                for x in x_values:
                    runs = [
                        run
                        for run in result.runs
                        if run.parameters.get(x_name) == x and run.parameters.get(y_name) == y
                    ]
                    row.append(_stats_for_runs(runs)["success_rate"] if runs else 0.0)
                matrix.append(row)

            fig, ax = plt.subplots(figsize=(7, 4.8))
            image = ax.imshow(matrix, aspect="auto", vmin=0.0, vmax=1.0)
            ax.set_xticks(range(len(x_values)), [str(v) for v in x_values])
            ax.set_yticks(range(len(y_values)), [str(v) for v in y_values])
            ax.set_xlabel(x_name)
            ax.set_ylabel(y_name)
            ax.set_title(f"Success rate: {y_name} vs {x_name}")
            fig.colorbar(image, ax=ax, label="Success rate")
            fig.tight_layout()

            path = output_dir / f"heatmap_success_{y_name}_vs_{x_name}.png"
            fig.savefig(path, dpi=160)
            plt.close(fig)
            paths.append(path)

    return paths


def generate_analysis_artifacts(result: MonteCarloExperimentResult, output_dir: Path) -> list[Path]:
    """Generate CSV and plot artifacts for MC analysis.

    The function is intentionally optional-dependency friendly: if matplotlib is
    unavailable, CSV artifacts are still produced and plot generation is skipped.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    artifacts: list[Path] = []

    effects_path = output_dir / "parameter_effects.csv"
    save_parameter_effects_csv(result, effects_path)
    artifacts.append(effects_path)

    plots_dir = output_dir / "plots"
    artifacts.extend(_plot_status_counts(result, plots_dir))
    artifacts.extend(_plot_final_time_histogram(result, plots_dir))
    artifacts.extend(_plot_success_by_parameter(result, plots_dir))
    artifacts.extend(_plot_pairwise_heatmaps(result, plots_dir))

    return artifacts
