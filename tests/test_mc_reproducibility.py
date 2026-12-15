"""Regression for the per-job seed, including the engine's private RNG."""

import json
import random
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict

from rapn.client import mc_cli
from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.mc.runner import _run_single_mc_job


def model_file(tmp_path):
    path = tmp_path / "stochastic.yaml"
    path.write_text("""rng_seed: 999
delta_t: 0.1
marking: {Ready: 1, successes: 0, failures: 0, sampled: 0}
transitions:
  - name: Try
    duration: 0.3
    sigma: 0.1
    input_arcs: {Ready: 1}
    output_arcs: {Ready: 1, successes: 1}
    completion_probability: 0.5
    completion_failure_output_arcs: {Ready: 1, failures: 1}
    action_updates: {sampled: "uniform(0, 1)"}
""")
    return path


def job(path, seed):
    return dict(
        run_id=seed,
        run_seed=seed,
        model=str(path),
        param_set={},
        targets={},
        steps=120,
        max_time=None,
        success_cfg={},
        failure_cfg={},
        report_places=[],
        save_final_marking=True,
    )


def observable(result):
    data = asdict(result)
    data.pop("wall_time")
    return data


def test_loader_seed_override_preserves_yaml_default_and_accepts_zero(tmp_path):
    path = model_file(tmp_path)
    assert build_simulator_from_yaml(path)._rng.random() == random.Random(999).random()
    assert build_simulator_from_yaml(path, rng_seed=0)._rng.random() == random.Random(0).random()


def test_mc_seed_controls_actions_durations_and_engine_outcomes(tmp_path):
    path = model_file(tmp_path)
    jobs = [job(path, seed) for seed in range(8)]
    first = [observable(_run_single_mc_job(item)) for item in jobs]
    random.seed(987654)
    second = [observable(_run_single_mc_job(item)) for item in jobs]
    assert first == second
    assert len({item["final_marking"]["sampled"] for item in first}) > 1
    # A fixed YAML rng_seed must not make all engine outcome streams identical.
    assert (
        len(
            {
                (item["final_marking"]["successes"], item["final_marking"]["failures"])
                for item in first
            }
        )
        > 1
    )


def test_mc_seed_is_independent_of_worker_count_and_submission_order(tmp_path):
    jobs = [job(model_file(tmp_path), seed) for seed in range(8)]
    expected = {j["run_id"]: observable(_run_single_mc_job(j)) for j in jobs}
    with ProcessPoolExecutor(max_workers=2) as pool:
        actual = {r.run_id: observable(r) for r in pool.map(_run_single_mc_job, reversed(jobs))}
    assert actual == expected


def test_cli_worker_override_preserves_seeded_scientific_results(tmp_path, monkeypatch):
    model = model_file(tmp_path)
    config = tmp_path / "mc.yaml"
    config.write_text(
        json.dumps(
            {
                "model": str(model),
                "runs": 8,
                "steps": 120,
                "seed": 42,
                "workers": 1,
                "save_final_marking": True,
            }
        )
    )
    results = []
    for workers in [1, 2]:
        output = tmp_path / f"workers-{workers}"
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "rapn-mc",
                "--config",
                str(config),
                "--workers",
                str(workers),
                "--output-dir",
                str(output),
                "--no-html",
                "--no-analysis",
            ],
        )
        mc_cli.main()
        runs = json.loads((output / "summary.json").read_text())
        for run in runs:
            run.pop("wall_time")
        results.append(runs)
    assert results[0] == results[1]
    assert len({run["final_marking"]["sampled"] for run in results[0]}) > 1
