from __future__ import annotations

from rapn.mc.runner import run_monte_carlo


def test_monte_carlo_runs_and_saves_summary(simple_model_path, tmp_path):
    output_dir = tmp_path / "mc_results"

    config = {
        "model": str(simple_model_path),
        "steps": 5,
        "runs": 2,
        "output_dir": str(output_dir),
        "report": {
            "html": True,
        },
    }

    result = run_monte_carlo(config)

    assert len(result.runs) == 2
    assert (output_dir / "summary.csv").exists()
    assert (output_dir / "summary.json").exists()
    assert (output_dir / "report.html").exists()


def test_monte_carlo_records_run_fields(simple_model_path, tmp_path):
    output_dir = tmp_path / "mc_results"

    result = run_monte_carlo(
        {
            "model": str(simple_model_path),
            "steps": 5,
            "runs": 1,
            "output_dir": str(output_dir),
        }
    )

    run = result.runs[0]

    assert run.run_id == 0
    assert run.requested_steps == 5
    assert run.executed_steps >= 0
    assert run.wall_time >= 0.0
    assert isinstance(run.status, str)
    assert isinstance(run.termination_reason, str)
