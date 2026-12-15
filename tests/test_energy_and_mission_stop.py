import pytest

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.mc.runner import _run_single_mc_job
from rapn.mc.termination import time_limit_reached
from rapn.simulation.runner import run_simulation


@pytest.mark.parametrize("dt", [0.05, 0.1, 0.2])
@pytest.mark.parametrize("duration", [0.25, 0.5])
def test_resource_and_action_integrate_actual_duration(tmp_path, dt, duration):
    p = tmp_path / "model.yaml"
    p.write_text(f"""delta_t: {dt}
marking: {{Ready: 1, energy: 10, action_energy: 10}}
resource_places: [energy]
transitions:
- name: Charge
  duration: {duration}
  input_arcs: {{Ready: 1}}
  resource_rates: {{energy: 5}}
  action_updates: {{action_energy: "action_energy + 5 * dt"}}
""")
    sim = build_simulator_from_yaml(p)
    run_simulation(sim, 30)
    assert sim.marking["energy"] == pytest.approx(10 + 5 * duration)
    assert sim.marking["action_energy"] == pytest.approx(10 + 5 * duration)


@pytest.mark.parametrize(
    "outcome,status", [("mission_success", "completed"), ("mission_failure", "failed")]
)
def test_mc_stops_despite_background_activity(tmp_path, outcome, status):
    p = tmp_path / "model.yaml"
    p.write_text(f"""delta_t: 0.1
marking: {{Ready: 1, mission_success: 0, mission_failure: 0, energy: 100}}
transitions:
- name: Outcome
  duration: 0.2
  input_arcs: {{Ready: 1}}
  output_arcs: {{{outcome}: 1}}
- name: Background
  duration: 100
  action_updates: {{energy: "energy - dt"}}
""")
    job = dict(
        run_id=0,
        run_seed=42,
        model=str(p),
        param_set={},
        targets={},
        steps=1000,
        max_time=10,
        success_cfg={"places": {"mission_success": 1}},
        failure_cfg={"places": {"mission_failure": 1}},
        report_places=[],
        save_final_marking=True,
    )
    result = _run_single_mc_job(job)
    assert result.status == status
    assert result.final_time < 0.5
    assert result.final_marking["energy"] > 99.5
    job["success_cfg"] = {}
    job["failure_cfg"] = {}
    job["max_time"] = 0.5
    result = _run_single_mc_job(job)
    assert (result.status, result.termination_reason) == ("timeout", "time_limit")
    assert result.final_time == pytest.approx(0.5)


def test_deadline_tolerates_accumulated_clock_roundoff():
    assert time_limit_reached(9999.999999981, 10000)
    assert not time_limit_reached(9999.9, 10000)
