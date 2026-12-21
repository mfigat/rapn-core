# RAPN YAML model format

RAPN models are YAML files. Large models may be split into multiple files with
`includes`.

## Top-level fields

```yaml
metadata:
  name: rover_example

delta_t: 0.1
selection_policy: priority
rng_seed: 42
allow_multiple_instances_of_same_transition: false

resource_places:
  - energy

marking:
  idle: 1
  energy: 100.0
  energy_max: 100.0

transitions: []
```

Common fields:

| Field | Purpose |
|---|---|
| `metadata` | Optional descriptive metadata |
| `delta_t` | Finite simulation time step, strictly greater than zero |
| `selection_policy` | `priority`, `random`, or `priority_prob` |
| `rng_seed` | Engine selection/outcome seed; see [Python randomness](api.md#randomness-and-reproducibility) for durations and actions |
| `allow_multiple_instances_of_same_transition` | Global concurrent-instance switch |
| `resource_places` | Places treated as resources for summaries |
| `marking` | Initial real-valued marking/state |
| `transitions` | Transition definitions |
| `includes` | Relative paths to included subnet YAML files |

Duration and `sigma` must be finite, nonnegative numbers. Zero duration is valid;
zero `delta_t` is not. Invalid timing values raise `ValueError`.

## Transition fields

```yaml
- name: drive
  duration: 2.0
  sigma: 0.2
  distribution: normal
  priority: 2
  fire_probability: 0.99
  completion_probability: 0.995
  # Alternatively, express completion failure directly (number or marking key):
  # completion_failure_probability: drive_failure_probability

  input_arcs:
    idle: 1
  output_arcs:
    idle: 1

  inhibitor_arcs:
    failed: 1

  resource_rates:
    energy: -2.5
  resource_limits:
    energy: [0.0, 100.0]

  guard: "energy > 20 and target_visible"

  action_ctx:
    max_speed: 2.0
  action_updates:
    distance: "distance + max_speed * dt"
```

Additional failure-output fields supported by the loader are:

```yaml
fire_failure_output_arcs:
  start_failure: 1

completion_failure_output_arcs:
  execution_failure: 1
```

## Reservations and concurrent resource limits

Starting a transition reserves its resource budget for its sampled duration.
Admission subtracts existing reservations for consumption (or adds them for
production). It also protects the limits of executions already in progress:
consumers use the highest active consumer lower bound, and producers use the
lowest active producer upper bound, including transitions started in the same
step. These extra bounds are released when their executions finish.

For example, a long action reserving energy down to 100 prevents a new
background consumer from reserving energy below 100, even if that background
transition's own lower bound is 0. The background transition waits until its
reservation is safe. Resource interruption checks remain enabled.

Reservations cover current executions, not future restarts of periodic
transitions. Therefore a periodic platform consumer can be delayed by an
existing action. Models requiring uninterrupted platform consumption must
budget that consumption over the action's full duration explicitly; the
scheduler does not infer it from future platform restarts.

## Expressions

Guards and action updates can reference marking variables. Action expressions
also receive `dt`, the time increment applied to the active transition during
the current simulator update. Mathematical helper functions used by the engine
include common operations such as `sqrt`, `min`, and `max`.

## Multi-file models

```yaml
includes:
  - subnetworks/mobility.yaml
  - subnetworks/perception.yaml

marking:
  mission_active: 1
```

Included transitions are appended and markings are merged. Duplicate transition
names are rejected. Relative include paths are resolved relative to the file
that declares them.

See the [Templates](templates.md) page for working models of each feature.

## Distinguish unsuccessful execution paths

See [Transition outcomes](transition-outcomes.md) for the differences between
unsuccessful activation, unsuccessful completion, and inhibition of an active
transition, including a deterministic executable example and observed outputs.
