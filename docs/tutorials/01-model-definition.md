# Tutorial 1 — define a RAPN model

This tutorial builds a RAPN model directly in YAML. It starts from the smallest
useful net and then adds timing, resources, guards, uncertainty, executable
actions, and multi-file composition.

The terminology follows Section II of [the RAPN article](https://doi.org/10.1109/LRA.2026.3754631). The software uses the same main concepts:
places and transitions, real-valued markings, normal/inhibitor/resource/error
behavior, timed execution, guards, transition-selection policies, stochastic
start/completion outcomes, and executable marking updates.

## 1. Minimal model

Create `net.yaml`:

<!-- test: minimal-model -->
```yaml
delta_t: 0.1
selection_policy: priority
allow_multiple_instances_of_same_transition: false

marking:
  Ready: 1
  Done: 0

transitions:
  - name: Execute
    duration: 1.0
    input_arcs:
      Ready: 1
    output_arcs:
      Done: 1
```

Run it:

```bash
rapn net.yaml --steps 30 --trace-detail full
```

The initial marking has one token in `Ready`. `Execute` consumes it when the
transition starts and produces one token in `Done` after its duration elapses.

## 2. Top-level model fields

A fuller model can contain:

```yaml
metadata:
  name: rover_example
  description: Small resource-aware rover model

delta_t: 0.1
selection_policy: priority
rng_seed: 42
allow_multiple_instances_of_same_transition: false

resource_places:
  - energy

marking:
  Idle: 1
  Done: 0
  Failed: 0
  energy: 100.0
  energy_max: 100.0

transitions: []
```

| Field | Meaning |
|---|---|
| `metadata` | Optional descriptive metadata. |
| `delta_t` | Simulator time increment used to update active transitions. |
| `selection_policy` | `priority`, `random`, or `priority_prob`. `priority_prob` is the implementation name for priority-weighted probabilistic selection. |
| `rng_seed` | Optional random seed for a reproducible single run. |
| `allow_multiple_instances_of_same_transition` | Global default controlling whether another instance of an already active transition may start. |
| `resource_places` | Places treated as resources by RAPN tooling. |
| `marking` | Initial real-valued marking/state variables. |
| `transitions` | Transition definitions. |
| `includes` | Relative paths to YAML subnet files. |

RAPN markings are not restricted to integer token counts. They may also hold
continuous quantities such as energy, distance, coordinates, time, or design
parameters.

## 3. Normal input and output arcs

```yaml
- name: Pick
  duration: 2.0
  input_arcs:
    Ready: 1
    SampleAvailable: 1
  output_arcs:
    CarryingSample: 1
```

`input_arcs` are consumed when activation succeeds. `output_arcs` are produced
when the transition completes successfully.

## 4. Timing and duration uncertainty

A deterministic duration is:

```yaml
duration: 5.0
```

RAPN also supports stochastic duration sampling:

```yaml
duration: 5.0
sigma: 1.0
distribution: normal
```

or:

```yaml
duration: 5.0
sigma: 1.0
distribution: uniform
```

With `sigma: 0`, the duration is deterministic.

## 5. Guards

A guard is a safe expression evaluated over the current marking:

```yaml
- name: StartDrive
  duration: 1.0
  guard: "energy > 20 and target_visible > 0"
```

Useful operators include arithmetic, comparisons, `and`, `or`, and `not`.
Whitelisted mathematical helpers include `sin`, `cos`, `tan`, `sqrt`, `abs`,
`min`, `max`, `atan2`, `clamp`, `wrap_pi`, and selected random helpers.

A guard should only reference names available in the marking.

## 6. Inhibitor arcs

An inhibitor arc blocks a transition when a threshold is reached:

```yaml
- name: Operate
  duration: 1.0
  inhibitor_arcs:
    Failed: 1
```

Here the transition cannot start when `Failed >= 1`.

## 7. Resources

Declare resource places:

```yaml
resource_places:
  - energy

marking:
  Idle: 1
  energy: 100.0
  energy_max: 100.0
```

Then specify a rate and bounds on a transition:

```yaml
- name: Drive
  duration: 10.0
  input_arcs:
    Idle: 1
  output_arcs:
    Idle: 1
  resource_rates:
    energy: -2.5
  resource_limits:
    energy: [0.0, energy_max]
```

The resource marking evolves while the transition is active. A negative rate
consumes a resource and a positive rate produces it. Bounds are checked by the
execution semantics before/during execution.

`resource_rates` and `resource_limits` may reference numeric marking values,
which is useful for parameterized models.

## 8. Start and completion uncertainty

RAPN distinguishes failure to start from failure to complete.

```yaml
- name: Perceive
  duration: 1.0
  fire_probability: 0.95
  completion_probability: 0.99
  fire_failure_output_arcs:
    StartFailure: 1
  completion_failure_output_arcs:
    CompletionFailure: 1
```

Both probabilities are in `[0, 1]`. They may also be supplied by marking
variables, for example:

```yaml
marking:
  perception_reliability: 0.98

transitions:
  - name: Perceive
    fire_probability: perception_reliability
```

This is useful when Monte Carlo analysis varies reliability parameters.

For failure-oriented models, `completion_failure_probability` is the
complementary form of `completion_probability`. Its value is resolved when the
model is loaded, and one Bernoulli trial is made each time an active transition
completes:

```yaml
marking:
  drive_failure_probability: 0.02

transitions:
  - name: Drive
    duration: 1.0
    completion_failure_probability: drive_failure_probability
    completion_failure_output_arcs:
      MobilityFailed: 1
```

Specify either `completion_probability` or `completion_failure_probability`,
not both.

## 9. Priorities and conflict resolution

```yaml
selection_policy: priority

transitions:
  - name: SafetyAction
    priority: 100
    # ...

  - name: NominalAction
    priority: 10
    # ...
```

Available policies are:

- `priority` — higher priority is considered first;
- `random` — uniform random selection among candidates;
- `priority_prob` — probabilistic selection weighted by transition priority.

## 10. Executable action updates

RAPN can update marking variables while a transition is active:

```yaml
marking:
  x: 0.0
  velocity: 2.0

transitions:
  - name: Move
    duration: 5.0
    action_updates:
      x: "x + velocity * dt"
```

`dt` is supplied by the simulator for the current active-transition update.
Additional constants can be given using `action_ctx`:

```yaml
action_ctx:
  gain: 0.5
action_updates:
  x: "x + gain * velocity * dt"
```

Updates are evaluated in YAML/dictionary order. After an updated variable is
written, its new value is available to subsequent expressions in the same
`action_updates` block. Keep that ordering explicit when one update depends on
another.

## 11. Per-transition multiple instances

The global setting can be overridden for one transition:

```yaml
allow_multiple_instances_of_same_transition: false

transitions:
  - name: ServeRequest
    allow_multiple_instances: true
```

This is useful when one RAPN transition represents multiple concurrent
instances of the same activity.

## 12. Multi-file models

Large models should be split into subnetworks:

```text
my_model/
├── main.yaml
└── subnetworks/
    ├── mobility.yaml
    └── perception.yaml
```

`main.yaml`:

```yaml
includes:
  - subnetworks/mobility.yaml
  - subnetworks/perception.yaml

marking:
  MissionActive: 1
```

Included transitions are appended, resource-place lists are merged, and
markings are combined. Duplicate transition names are rejected. Include paths
are relative to the YAML file containing the `includes` declaration.

A working multi-file model is available at:

```text
src/rapn/templates/05_advanced/03_multi_robot_charging_two_A_one_B/
```

Run it directly:

```bash
rapn src/rapn/templates/05_advanced/03_multi_robot_charging_two_A_one_B/main.yaml \
  --steps 1000 \
  --trace-detail compact
```

## 13. A compact rover example

<!-- test: rover-model -->
```yaml
delta_t: 0.1
selection_policy: priority

resource_places: [energy]

marking:
  Idle: 1
  Done: 0
  Failed: 0
  energy: 50.0
  energy_max: 50.0
  distance: 0.0
  max_speed: 2.0

transitions:
  - name: Drive
    duration: 5.0
    input_arcs: {Idle: 1}
    output_arcs: {Done: 1}
    inhibitor_arcs: {Failed: 1}
    guard: "energy > 5"
    resource_rates:
      energy: -1.0
    resource_limits:
      energy: [0.0, energy_max]
    completion_probability: 0.99
    completion_failure_output_arcs:
      Failed: 1
    action_updates:
      distance: "distance + max_speed * dt"
```

This one transition already combines task state, a continuous resource,
execution time, a guard, reliability, failure propagation, and an executable
state update—the combination that makes RAPN useful for architecture-level
simulation.

## 14. Where to go next

- [Tutorial 2 — headless run configuration](02-headless-config.md)
- [Tutorial 3 — Pygame scene configuration](03-pygame-scene.md)
- [Tutorial 4 — Monte Carlo configuration](04-monte-carlo.md)
- [Tutorial 5 — experiment campaigns](05-campaigns.md)
- [Built-in templates](../templates.md) for the five progressive example families

## Model drawing example

After defining the model, draw it with:

```bash
rapn-draw net.yaml --detail-level full
```

<div class="image-grid" markdown="1">
  <figure markdown="1">

![Minimal RAPN drawing](../assets/minimal_net_initial.svg)

    <figcaption>A minimal RAPN model rendered by <code>rapn-draw</code>.</figcaption>
  </figure>
  <figure markdown="1">

![Resource-aware RAPN drawing](../assets/resources_net_initial.svg)

    <figcaption>A slightly richer model showing how RAPN structure can be documented visually.</figcaption>
  </figure>
</div>

<div class="nav-buttons" markdown="1">
[Tutorial roadmap](00-roadmap.md){ .rapn-button .secondary }
[Next: headless configuration](02-headless-config.md){ .rapn-button }
</div>
