import json
import math
from dataclasses import replace

import pytest

from rapn.mc.html_report import generate_html_report
from rapn.mc.result import MonteCarloExperimentResult as Result
from rapn.mc.result import MonteCarloRunResult as Run
from rapn.mc.runner import run_monte_carlo
from rapn.mc.statistics import (
    compute_basic_stats,
    compute_grouped_stats,
    compute_reported_stats,
    wilson_interval,
)


def run(status="failed", **kwargs):
    return Run(0, 42, status, "test", 10, 5, 10.0, 2.0, **kwargs)


def test_wilson_boundaries():
    assert wilson_interval(0, 10)[0] == 0.0
    assert wilson_interval(10, 10)[1] == 1.0
    assert wilson_interval(0, 0) == (None, None)
    assert wilson_interval(0, 50)[1] == pytest.approx(0.0713475991)
    assert wilson_interval(50, 50)[0] == pytest.approx(0.9286524009)
    assert wilson_interval(37, 50) == pytest.approx((0.60446842735, 0.84128472506))
    with pytest.raises(ValueError):
        wilson_interval(2, 1)


def test_mixed_configs_have_no_pooled_binomial_interval():
    result = Result([run(parameters={"speed": 1}), run("completed", parameters={"speed": 2})])
    assert compute_basic_stats(result)["success_ci95_low"] is None
    groups = compute_grouped_stats(result)
    assert len(groups) == 2
    assert all(g["success_ci95_low"] is not None for g in groups)


def test_successful_time_excludes_failures_and_timeout():
    result = Result([replace(run("completed"), final_time=20), run(), run("timeout")])
    stats = compute_basic_stats(result)
    assert stats["mean_successful_final_time"] == 20
    assert stats["mean_final_time"] == pytest.approx(40 / 3)
    assert stats["sum_worker_wall_time"] == 6
    assert compute_basic_stats(Result([run()]))["mean_successful_final_time"] is None
    assert compute_basic_stats(Result([]))["median_wall_time"] is None


def test_reported_missing_nonfinite_and_sample_sd():
    result = Result(
        [run(reported_values={"samples": x}) for x in [1, 3, None, "bad", float("nan")]]
    )
    row = compute_reported_stats(result)[0]
    assert row["n"] == 2 and row["missing_runs"] == 3
    assert row["mean"] == 2 and row["sample_std"] == pytest.approx(math.sqrt(2))
    assert compute_reported_stats(Result([run(reported_values={"x": 1})]))[0]["sample_std"] is None


def test_html_groups_do_not_treat_statistics_as_parameters(tmp_path):
    path = tmp_path / "report.html"
    generate_html_report(Result([run(parameters={"speed": 5})]), path)
    html = path.read_text()
    assert "Success 95% CI" in html and "N/A" in html
    assert '<meta charset="utf-8">' in html
    assert "&ndash;" in html and "â€“" not in html
    assert html.index("Mission Metrics") < html.index("Plots")
    assert html.index("Plots") < html.index("Parameter effects")
    assert html.index("Parameter effects") < html.index("Numeric metrics by configuration")
    assert "speed=5" in html and "deadlock_runs=" not in html
    assert "configuration_count=" not in html


def test_runtime_and_exports(simple_model_path, tmp_path):
    result = run_monte_carlo(
        dict(
            model=str(simple_model_path),
            steps=3,
            runs=2,
            output_dir=str(tmp_path),
            report={"html": True},
        )
    )
    data = json.loads((tmp_path / "stats.json").read_text())
    assert data["runtime_metadata"]["workers"] == 1
    assert result.metadata["execution_elapsed_seconds"] > 0
    assert "reported_metrics_by_configuration" in data
    assert "success_ci95_low" in (tmp_path / "grouped_stats.csv").read_text()
