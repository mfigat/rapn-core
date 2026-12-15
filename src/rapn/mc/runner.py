from __future__ import annotations

import os
import random
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from tqdm import tqdm

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.mc.analysis import generate_analysis_artifacts
from rapn.mc.html_report import generate_html_report
from rapn.mc.injection import inject_parameters
from rapn.mc.result import MonteCarloExperimentResult, MonteCarloRunResult
from rapn.mc.sampling import generate_parameter_sets, parameter_targets
from rapn.mc.termination import classify_termination, should_stop_mc
from rapn.mc.writers import (
    save_grouped_stats_csv,
    save_stats_json,
    save_summary_csv,
    save_summary_json,
)
from rapn.simulation.runner import run_simulation


def _final_marking(simulator: Any) -> dict[str, Any]:
    marking = getattr(simulator, "marking", {})
    return dict(marking) if isinstance(marking, dict) else {}


def _get_reported_values(simulator, report_places: list[dict]) -> dict:
    marking = getattr(simulator, "marking", {})
    values = {}

    for item in report_places or []:
        name = item["name"]
        target = item["target"]

        if target.startswith("marking."):
            place = target.removeprefix("marking.")
            values[name] = marking.get(place, "")
        else:
            values[name] = ""

    return values


def _resolve_workers(value):
    cpu_count = os.cpu_count() or 1

    if value is None:
        return 1

    if isinstance(value, int):
        return max(1, value)

    value = str(value).strip().lower()

    if value == "auto":
        return max(1, cpu_count)

    if value.startswith("auto-"):
        offset = int(value.removeprefix("auto-"))
        return max(1, cpu_count - offset)

    return max(1, int(value))


def _marking_overrides_from_mc_params(
    param_set: dict[str, Any],
    targets: dict[str, str],
) -> dict[str, Any]:
    overrides = {}

    for name, value in param_set.items():
        target = targets.get(name)
        if isinstance(target, str) and target.startswith("marking."):
            place = target.removeprefix("marking.")
            overrides[place] = value

    return overrides


def _run_single_mc_job(job: dict[str, Any]) -> MonteCarloRunResult:
    run_id = job["run_id"]
    run_seed = job["run_seed"]

    if run_seed is not None:
        random.seed(run_seed)

    run_start = time.perf_counter()

    marking_overrides = _marking_overrides_from_mc_params(
        job["param_set"],
        job["targets"],
    )

    simulator = build_simulator_from_yaml(
        job["model"],
        marking_overrides=marking_overrides,
        rng_seed=run_seed,
    )

    simulator.profiling_enabled = bool(job.get("step_profile", False))

    simulator.record_trace = bool(job.get("record_trace", False))

    inject_parameters(simulator, job["param_set"], job["targets"])

    initial_marking = dict(simulator.marking)

    sim_start = time.perf_counter()
    run_simulation(
        simulator,
        job["steps"],
        stop_condition=lambda sim: should_stop_mc(
            sim, job["max_time"], job["success_cfg"], job["failure_cfg"], initial_marking
        ),
    )
    sim_time = time.perf_counter() - sim_start

    # Added - for profiling purposes:
    if job.get("step_profile", False):
        print(f"\n[STEP PROFILE] run={run_id}")
        for name, total in sorted(
            simulator.profiling_data.items(),
            key=lambda x: x[1],
            reverse=True,
        ):
            count = simulator.profiling_counts.get(name, 1)
            avg_ms = 1000.0 * total / count
            print(f"  {name:40s} total={total:.3f}s avg={avg_ms:.3f}ms calls={count}")

        # ###################################
        # Guard calls:
        print("\n[GUARD CALLS TOP 20]")

        guard_counts = {
            name.removeprefix("guard_calls."): count
            for name, count in simulator.profiling_counts.items()
            if name.startswith("guard_calls.")
        }

        total_guard_calls = sum(guard_counts.values())

        for name, count in sorted(
            guard_counts.items(),
            key=lambda x: x[1],
            reverse=True,
        )[:20]:
            pct = 100.0 * count / total_guard_calls
            print(f"  {name:50s} calls={count:10d} ({pct:5.1f}%)")
        # ###################################

    # End of profiling code

    classify_start = time.perf_counter()

    status, reason = classify_termination(
        simulator,
        job["steps"],
        job["max_time"],
        success=job["success_cfg"],
        failure=job["failure_cfg"],
        initial_marking=initial_marking,
    )

    classify_time = time.perf_counter() - classify_start

    result_start = time.perf_counter()

    result = MonteCarloRunResult(
        run_id=run_id,
        seed=run_seed,
        status=status,
        termination_reason=reason,
        requested_steps=job["steps"],
        executed_steps=getattr(simulator, "step_index", job["steps"]),
        final_time=getattr(simulator, "time", 0.0),
        wall_time=time.perf_counter() - run_start,
        parameters=dict(job["param_set"]),
        reported_values=_get_reported_values(
            simulator,
            job["report_places"],
        ),
        final_marking=(_final_marking(simulator) if job.get("save_final_marking", False) else {}),
    )
    result_time = time.perf_counter() - result_start

    if job.get("benchmark_mode", False):
        print(
            f"[MC BENCHMARK] run={run_id}] "
            f"simulation={sim_time:.3f}s, "
            f"classify={classify_time:.3f}s, "
            f"result_build={result_time:.3f}s, "
            f"total={result.wall_time:.3f}s"
        )

    return result


def run_monte_carlo(config: dict[str, Any]) -> MonteCarloExperimentResult:
    campaign_start = time.perf_counter()
    model = config["model"]
    steps = int(config.get("steps", 100))
    runs = int(config.get("runs", 10))
    max_time = config.get("max_time")
    base_seed = config.get("seed")
    workers = _resolve_workers(config.get("workers", 1))

    sampling_cfg = config.get("sampling", {})
    sampling_mode = sampling_cfg.get("mode", "grid")
    samples = sampling_cfg.get("samples")

    parameters = config.get("parameters", {})
    param_sets = generate_parameter_sets(
        parameters,
        mode=sampling_mode,
        samples=samples,
        seed=base_seed,
    )
    targets = parameter_targets(parameters)

    success_cfg = config.get("success", {})
    failure_cfg = config.get("failure", {})

    output_dir = Path(config.get("output_dir", "mc_results"))
    output_dir.mkdir(parents=True, exist_ok=True)

    report_cfg = config.get("report", {})
    html_live_raw = report_cfg.get("html_live")
    html_live_seconds = int(html_live_raw) if html_live_raw else None

    total_runs = len(param_sets) * runs
    seed_rng = random.Random(base_seed)

    jobs: list[dict[str, Any]] = []
    run_id = 0

    # Define all jobs to be executed. This allows us to easily track progress and update live reports.
    for param_set in param_sets:
        for _ in range(runs):
            run_seed = seed_rng.randint(0, 2**31 - 1) if base_seed is not None else None

            jobs.append(
                {
                    "run_id": run_id,
                    "run_seed": run_seed,
                    "model": model,
                    "param_set": param_set,
                    "targets": targets,
                    "steps": steps,
                    "max_time": max_time,
                    "success_cfg": success_cfg,
                    "failure_cfg": failure_cfg,
                    "record_trace": bool(config.get("record_trace", False)),
                    "report_places": config.get("report_places", []),
                    "save_final_marking": bool(config.get("save_final_marking", False)),
                    "benchmark_mode": bool(config.get("benchmark_mode", False)),
                    "step_profile": bool(config.get("step_profile", False)),
                }
            )

            run_id += 1

    results: list[MonteCarloRunResult] = []
    last_html_update = time.perf_counter()

    if html_live_seconds and report_cfg.get("html", False):
        generate_html_report(
            MonteCarloExperimentResult(results),
            output_dir / "report.html",
            artifacts=[],
            config=config,
            live_refresh_seconds=html_live_seconds,
            completed_runs=0,
            total_runs=total_runs,
        )

    progress = tqdm(total=total_runs, desc=f"MC runs ({workers} workers)", unit="run")

    # Execute jobs

    # Single worker differentiates from multiple workers in that we can update the progress bar and live report after each run, rather than waiting for batches of runs to complete. This provides a smoother and more responsive experience when running with a single worker.
    if workers == 1:
        for job in jobs:
            result = _run_single_mc_job(job)
            results.append(result)

            progress.update(1)
            progress.set_postfix(
                status=result.status,
                wall=f"{result.wall_time:.2f}s",
                sim_t=f"{result.final_time:.1f}",
            )

            if html_live_seconds:
                now = time.perf_counter()
                if now - last_html_update >= html_live_seconds:
                    partial_experiment = MonteCarloExperimentResult(results)
                    save_summary_json(partial_experiment, output_dir / "summary.json")
                    save_stats_json(partial_experiment, output_dir / "stats.json")

                    if report_cfg.get("html", False):
                        generate_html_report(
                            partial_experiment,
                            output_dir / "report.html",
                            artifacts=[],
                            config=config,
                            live_refresh_seconds=html_live_seconds,
                            completed_runs=len(results),
                            total_runs=total_runs,
                        )

                    last_html_update = now

    else:
        # Multiple workers - execute jobs:
        with ProcessPoolExecutor(max_workers=workers) as executor:
            # futures - a list of concurrent.futures.Future objects representing the execution of each job. We can iterate over these futures as they complete using as_completed, allowing us to process results and update progress in real-time, even when running multiple jobs in parallel.
            futures = [executor.submit(_run_single_mc_job, job) for job in jobs]

            for future in as_completed(futures):
                result = future.result()
                results.append(result)

                progress.update(1)
                progress.set_postfix(
                    status=result.status,
                    wall=f"{result.wall_time:.2f}s",
                    sim_t=f"{result.final_time:.1f}",
                )

                if html_live_seconds:
                    now = time.perf_counter()
                    if now - last_html_update >= html_live_seconds:
                        partial_experiment = MonteCarloExperimentResult(results)
                        save_summary_json(partial_experiment, output_dir / "summary.json")
                        save_stats_json(partial_experiment, output_dir / "stats.json")

                        if report_cfg.get("html", False):
                            generate_html_report(
                                partial_experiment,
                                output_dir / "report.html",
                                artifacts=[],
                                config=config,
                                live_refresh_seconds=html_live_seconds,
                                completed_runs=len(results),
                                total_runs=total_runs,
                            )

                        last_html_update = now

    progress.close()

    results.sort(key=lambda r: r.run_id)

    import os
    import platform

    experiment = MonteCarloExperimentResult(
        results,
        metadata={
            "execution_elapsed_seconds": time.perf_counter() - campaign_start,
            "execution_elapsed_scope": "MC setup and execution including live reporting, excluding final exports and plots",
            "workers": workers,
            "logical_cpu_count": os.cpu_count(),
            "platform": platform.platform(),
            "processor": platform.processor(),
            "python": platform.python_version(),
            "benchmark_mode": bool(config.get("benchmark_mode", False)),
            "step_profile": bool(config.get("step_profile", False)),
            "record_trace": bool(config.get("record_trace", False)),
        },
    )

    save_summary_csv(experiment, output_dir / "summary.csv")
    save_summary_json(experiment, output_dir / "summary.json")
    save_stats_json(experiment, output_dir / "stats.json")
    save_grouped_stats_csv(experiment, output_dir / "grouped_stats.csv")

    artifacts = []
    if (
        report_cfg.get("analysis", True)
        or report_cfg.get("plots", False)
        or report_cfg.get("html", False)
    ):
        artifacts = generate_analysis_artifacts(experiment, output_dir)

    if report_cfg.get("html", False):
        generate_html_report(
            experiment,
            output_dir / "report.html",
            artifacts=artifacts,
            config=config,
            live_refresh_seconds=None,
            completed_runs=len(results),
            total_runs=total_runs,
        )

    return experiment
