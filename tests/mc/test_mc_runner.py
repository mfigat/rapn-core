from pathlib import Path

from rapn.mc.config import load_mc_config
from rapn.mc.runner import run_monte_carlo
from rapn.mc.statistics import compute_basic_stats

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def test_mc_runs_all_parameter_combinations(tmp_path):
    config_path = FIXTURES_DIR / "simple_mc.yaml"

    config = load_mc_config(config_path)
    config["output_dir"] = tmp_path / "mc_results"
    result = run_monte_carlo(config)

    # 3 t1 durations × 10 repetitions
    expected_runs = 3 * 10

    assert len(result.runs) == expected_runs

    combinations = {run.parameters["t1_duration"] for run in result.runs}

    expected_combinations = {2.0, 3.0, 4.0}

    assert combinations == expected_combinations


def test_mc_basic_statistics_are_computed(tmp_path):
    config_path = FIXTURES_DIR / "simple_mc.yaml"

    config = load_mc_config(config_path)
    config["output_dir"] = tmp_path / "mc_results"
    result = run_monte_carlo(config)
    stats = compute_basic_stats(result)

    assert stats["total_runs"] == len(result.runs)
    assert 0.0 <= stats["success_rate"] <= 1.0
    assert 0.0 <= stats["failure_rate"] <= 1.0
    assert 0.0 <= stats["timeout_rate"] <= 1.0
    assert 0.0 <= stats["deadlock_rate"] <= 1.0
