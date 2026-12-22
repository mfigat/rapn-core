# Python API

Use the Python API when embedding a model in your own program. YAML and the CLI
remain the shortest route for a standalone study. This page documents the main
entry points; internal helpers under `rapn.core` may change between releases.

## Load, execute and save a model

Run this complete example from an installed source checkout. It requires only
the base package. Choose a new output directory to preserve an earlier trace.

<!-- test: api-run -->
```python
from rapn import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation

sim = build_simulator_from_yaml("examples/headless/01_minimal/net.yaml", rng_seed=42)
sim.configure_trace(step_log_interval=10, record_execution_markings=False)
sim.log_current_step_state()  # include the state before the first step
run_simulation(sim, steps=5)

assert sim.marking["Ready"] == 0 and sim.marking["Done"] == 1
trace = sim.get_trace_dict()
assert trace["step_log"][-1]["marking"] == sim.marking
sim.save_trace_data("generated/api-run")
print("Ready=0, Done=1; trace saved in generated/api-run")
```

`save_trace_data` writes CSV files. Pass `save_json=True` to also write
`trace.json`. [Replay](tutorials/06-trace-animation.md) needs full tracing,
including every step and execution marking; the compact example above is for
routine inspection. `get_trace_dict()` contains `step_log` and
`transition_execution_log`, as well as diagnostic logs.

## Entry points and state

| Entry point | Contract |
| --- | --- |
| `rapn.build_simulator_from_yaml(yaml_file_path, marking_overrides=None, *, rng_seed=None)` | Returns a new simulator. Overrides initial marking before resolving aliases and model parameters. An explicit seed overrides the model's engine seed. |
| `rapn.load_rapn_from_yaml(yaml_file_path, marking_overrides=None)` | Returns the loaded model dictionary, without constructing a simulator. |
| `rapn.simulation.runner.run_simulation(simulator, steps, observers=None, *, stop_condition=None)` | Mutates `sim`, returns `None`, executes at most `steps` additional steps and retains the final trace sample. Calls observer hooks; a true stop predicate marks the simulator terminated. |
| `rapn.run_simulation(simulator, max_steps=1000)` | Compatibility entry point using the same execution loop; returns `sim`. Its keyword is `max_steps`, not `steps`. |
| `sim.step()` | Advances one iteration. When driving the engine yourself, stop when `sim.terminated` becomes true. |
| `sim.configure_trace(...)` | Sets sampling and execution/diagnostic recording options. `step_log_interval` must be at least one. |
| `sim.marking`, `sim.time`, `sim.step_index` | Current state, simulated time and completed iteration count. |
| `sim.terminated`, `sim.termination_time` | Model or stop-predicate termination. Reaching a caller's step limit alone does not set `terminated`. |

Termination is not a success claim: inspect your mission's output places.
Monte Carlo uses explicit [outcome predicates](monte-carlo.md) to classify runs.
Build a new simulator to reset a run. Reusing an instance continues its current
state and random stream.

## Public model types and units

`Transition(name, input_arcs, output_arcs, duration=0.0, ...)` defines a model
transition; optional guards, rates, bounds, actions and outcome fields follow the
[model format](model-format.md). `RAPNSimulator(marking, transitions,
delta_t=1.0, ...)` creates its mutable execution. Times and durations are seconds;
resource units belong to the model and rates are those units per second.
`ActiveTransition` is an engine-owned execution record for inspection, not a
dispatch API. `UNIFORM` and `NORMAL` are distribution names; `RESOURCE_ERROR` is
the reserved error-place name (`_resource_error`).

The documented entry points are the supported API for this alpha release, not
a long-term compatibility guarantee. Private helpers and trace internals are
implementation details. External execution is an explicit experimental extension:

| Method | Contract |
| --- | --- |
| `sim.external_execution(execution_id)` | Active external record or `None`. |
| `sim.resource_reservations()` | Copy of current remaining resource commitments. |
| `sim.advance_external(execution_id, elapsed)` | Account monotonic seconds since dispatch; return whether still active. Backward, negative or nonfinite observations raise `ValueError`. |
| `sim.complete_external(execution_id, *, succeeded, reason="external result")` | Complete after accounting elapsed time; return whether a result was applied. |
| `sim.cancel_external(execution_id, *, reason="cancelled", failure_outputs=True)` | Cancel and release reservations; return whether cancellation was applied. |

Unknown or terminal execution IDs return `False` from mutation methods. The
duration bound is exclusive for successful completion. See
[external actions](external-actions.md) for ordering and clock constraints.
`rapn-doc` documents a YAML model; it does not generate Python API documentation.

## Randomness and reproducibility

`rng_seed` controls the engine's transition selection and outcome decisions.
Duration sampling and stochastic action expressions use Python's module-level
`random` generator. For a reproducible single Python run, seed both **before
loading and executing the model**:

```python
import random
from rapn import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation

random.seed(42)
sim = build_simulator_from_yaml("net.yaml", rng_seed=42)
run_simulation(sim, steps=1000)
```

Use separate processes for independent concurrent stochastic runs; the global
random stream is shared by simulators in one process. `rapn-mc` seeds both
streams for each job when a study seed is configured. Record the model,
configuration, software/dependency versions and seed with research results.

## Constructing a small model in Python

```python
from rapn import RAPNSimulator, Transition, run_simulation

work = Transition("Work", {"Ready": 1}, {"Done": 1}, duration=1)
sim = RAPNSimulator(
    marking={"Ready": 1, "Done": 0},
    transitions={"Work": work},
    delta_t=0.1,
)
run_simulation(sim, max_steps=20)
assert sim.marking["Done"] == 1
```

`transitions` is a name-to-transition dictionary. `delta_t` must be finite and
positive; duration and `sigma` must be finite and nonnegative. Invalid timing
raises `ValueError`. Invalid guards raise `GuardError`; missing input files
raise normal filesystem errors. Models and their expressions must be trusted.

For maintainers, model loading lives in `rapn/io/yaml_loader.py`, execution in
`rapn/core/timed_petri_net.py`, and the shared loop/observer interface in
`rapn/simulation/`. Batch execution lives in `rapn/mc/` and `rapn/campaign/`;
clients adapt these components to commands. See [development](development.md)
for checks and [resource semantics](concepts.md#resource-admission-in-this-implementation)
for the limits of this implementation.
