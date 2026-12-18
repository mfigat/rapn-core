"""Invalid executions and malformed criteria must never produce MC successes."""

from types import SimpleNamespace

import pytest

from rapn.mc.termination import classify_termination, should_stop_mc


def simulator(marking):
    return SimpleNamespace(marking=marking, time=1.0, step_index=1)


@pytest.mark.parametrize("marking", [{"Done": 1}, {"goal": 1}, {}])
def test_resource_error_rejects_run_even_without_saved_marking(marking):
    sim = simulator(dict(marking, _resource_error=1))
    success = {"places": {"goal": 1}}
    with pytest.raises(ValueError, match="Resource integration error"):
        should_stop_mc(sim, None, success, {}, {})
    with pytest.raises(ValueError, match="Resource integration error"):
        classify_termination(sim, 10, None, success=success)


def test_default_failure_precedes_explicit_success():
    sim = simulator({"goal": 1, "Failed": 1})
    assert classify_termination(sim, 10, None, success={"places": {"goal": 1}}) == (
        "failed",
        "failed_reached",
    )


@pytest.mark.parametrize("condition", [{"gte": 1}, {}, {"ge": 1, "typo": 2}])
def test_malformed_predicate_is_rejected(condition):
    sim = simulator({"goal": 0})
    success = {"places": {"goal": condition}}
    with pytest.raises(ValueError, match="condition"):
        should_stop_mc(sim, None, success, {}, {})
    with pytest.raises(ValueError, match="condition"):
        classify_termination(sim, 10, None, success=success)


def test_mc_rejects_resource_error_before_export(tmp_path):
    from rapn.mc.runner import run_monte_carlo

    model = tmp_path / "invalid.yaml"
    model.write_text("""delta_t: 0.1
marking: {ready: 1, energy: 10}
resource_places: [energy]
transitions:
- name: drive
  duration: 1
  input_arcs: {ready: 1}
  output_arcs: {Done: 1}
  resource_rates: {energy: -1}
  resource_rate_updates: {energy: '-2'}
  resource_limits: {energy: [0, 20]}
""")
    output = tmp_path / "results"
    with pytest.raises(ValueError, match="Resource integration error"):
        run_monte_carlo(
            {
                "model": model,
                "runs": 1,
                "steps": 20,
                "output_dir": output,
                "save_final_marking": False,
            }
        )
    assert not (output / "summary.json").exists()
