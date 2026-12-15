# Python API

RAPN can be used without the command-line interface.

## Load and execute a model

```python
from rapn import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation

sim = build_simulator_from_yaml("net.yaml")
sim.configure_trace(
    step_log_interval=10,
    record_execution_markings=False,
    record_blocked_transitions=False,
)

sim.log_current_step_state()
run_simulation(sim, steps=1000)

print(sim.marking)
print(sim.time)
print(sim.terminated)
```

## Save trace artifacts

```python
sim.save_trace_data("generated/trace")
```

Opt into JSON only when needed:

```python
sim.save_trace_data("generated/trace", save_json=True)
```

## Access trace data in memory

```python
trace = sim.get_trace_dict()
print(len(trace["step_log"]))
print(len(trace["transition_execution_log"]))
```

## Build models programmatically

The public package exports the main model/simulator types:

```python
from rapn import RAPNSimulator, Transition
```

For reproducible research workflows, YAML models are usually preferable because
they keep the architecture and experiment configuration inspectable outside the
Python source code.
