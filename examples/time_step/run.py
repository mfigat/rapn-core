"""Print action-completion time separately from step-end observation time."""

from pathlib import Path

from rapn import build_simulator_from_yaml

model = Path(__file__).with_name("chain.yaml")
print("delta_t_s,event_completion_s,step_end_observation_s,final_energy_j")
for step in (1.0, 0.1, 0.01, 0.001):
    sim = build_simulator_from_yaml(model, rng_seed=0)
    sim.delta_t = step
    sim.check_enabled_for_next_step()
    while not sim.terminated:
        sim.step()
    completed = [
        event["end_time"]
        for event in sim._trace.transition_execution_log
        if event.get("event_type") == "transition" and event["status"] == "completed"
    ]
    print(f"{step:g},{max(completed):.6f},{sim.time:.6f},{sim.marking['Energy']:.6f}")
