# T4. Define a model

**Explore (Intermediate)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Write the rover’s building blocks in YAML: task flow, timing, guards, resources and failure handling. The small nets isolate mechanisms later combined in the sample-return mission.

## Before you start

Open a **terminal** (Bash on Linux/macOS, or WSL on Windows) in your RAPN Core
checkout, next to `pyproject.toml`. Complete [installation](../installation.md)
once, then reuse its `.venv` for this tutorial. A wheel installation alone does
not include these repository examples.

```bash
export RAPN_ROOT="$PWD"
source "$RAPN_ROOT/.venv/bin/activate"
python -c "import rapn; print('RAPN environment: ready')"
```

The activation check prints `RAPN environment: ready`. Unless a step explicitly
changes directories, keep this terminal in **`$RAPN_ROOT`**. Code blocks labelled
YAML are file contents, not terminal commands. Run command blocks in order.
Reusing a result directory may replace its files. Choose a new output directory
to preserve an earlier run.

This tutorial builds a RAPN model directly in YAML. It starts from the smallest
useful net and then adds timing, resources, guards, uncertainty, executable
actions, and multi-file composition.

The terminology follows Section II of [the RAPN article](https://doi.org/10.1109/LRA.2026.3754631). The software uses the same main concepts:
places and transitions, real-valued markings, normal/inhibitor/resource/error
behavior, timed execution, guards, transition-selection policies, stochastic
start/completion outcomes, and executable marking updates.

## 1. Minimal model

Create a folder for this exercise (the command is silent on success):

```bash
mkdir -p generated/tutorial-t4
touch generated/tutorial-t4/net.yaml
```

Open your text editor, create `generated/tutorial-t4/net.yaml`, paste the complete
model below and save it. Sections 2-12 illustrate individual fields and fragments.
Do not paste them all into the minimal file.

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
rapn generated/tutorial-t4/net.yaml --steps 30 --trace-detail full \
  --save-trace --no-save-html-analysis --output-dir generated/tutorial-t4/results
```

The initial marking has one token in `Ready`. `Execute` consumes it when the
transition starts and produces one token in `Done` after its duration elapses.

??? example "See the result of the minimal run"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    Step 10: time=1.00, enabled=[], active={}, marking={'Ready': 0, 'Done': 1, '_resource_error': 0}
    Final marking: {'Ready': 0, 'Done': 1, '_resource_error': 0}
    Trace data saved to: <checkout>/generated/tutorial-t4/results/trace_net
    ```

    `Execute` consumes `Ready` and completes once. The final marking is
    `Ready=0, Done=1`. The terminal reports the trace directory
    `generated/tutorial-t4/results/trace_net/`. Open `step_log.csv` there to
    inspect the marking. Intermediate log lines depend on the trace settings.

## 2. Top-level model fields

Top-level fields describe the whole simulation, rather than one transition.
Compared with the minimal Ready/Done model, this skeleton introduces an `energy`
resource, its initial quantity and a capacity parameter `energy_max`. `Idle`,
`Done` and `Failed` track task outcomes. The empty `transitions` list is a
placeholder, so this block alone does not perform work. Section 13 supplies a
complete rover using these ideas:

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

Normal arcs connect places and transitions as in a classical Petri net. They
transfer token quantities, while RAPN also distinguishes data, resource,
inhibitor and error connections. [T1](from-petri-nets-to-rapn.md) introduces the
basic notation. Figure 1 of the RA-L article gives the broader picture:

![Article Figure 1: five arc types and the conceptual transition lifecycle](../assets/tutorials/rapn-article-arcs.png)

*Author-supplied Figure 1 from Figat, Pinto and Mackey,
[Resource-Aware Petri Nets for Robotic Architecture Evaluation](https://doi.org/10.1109/LRA.2026.3754631).
Panel (a) distinguishes the five arc types. Panel (b) shows the published
conceptual lifecycle. This figure is not a claim of complete implementation/formalism
equivalence. Read the [resource reservation differences](../concepts.md#resource-reservation-semantics).*

In YAML, normal arcs use `input_arcs`/`output_arcs`. Data dependencies are expressed
through marking names in guards/actions, not a separate `data_arcs` field.
The following Pick action needs one Ready token and one available sample:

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

Duration is the simulated time between a successful start and completion.
For example, a deterministic five-second collection action uses:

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

For `normal`, 5 is the Gaussian mean parameter and 1 is its standard deviation.
Values near 5 are more likely than values far from it. Negative draws are
resampled, so the accepted distribution is a nonnegative truncated normal.
For `uniform`, every value from `max(0, duration - sigma)` to
`duration + sigma` is equally likely. The example samples from 4 to 6 seconds.
Here `sigma` is the half-width, not a standard deviation.

With `sigma: 0`, the duration is deterministic. These distributions model varying
action times, such as a collection operation that takes a different amount of
time on each attempt. Execution is advanced in `delta_t` steps. For repeatable
stochastic Python runs, seed both random streams as described in
[the API guide](../api.md#randomness-and-reproducibility).

## 5. Guards

A guard is a Boolean condition that must be true before a transition can start.
Its variable names refer to places/state entries in the current marking. For
example, `energy > 20` reads the current energy quantity, and
`target_visible > 0` checks whether that state entry indicates a visible target:

```yaml
- name: StartDrive
  duration: 1.0
  guard: "energy > 20 and target_visible > 0"
```

Useful operators include arithmetic, comparisons, `and`, `or`, and `not`.
Whitelisted mathematical helpers include `sin`, `cos`, `tan`, `sqrt`, `abs`,
`min`, `max`, `atan2`, `clamp`, `wrap_pi`, and selected random helpers.

A guard should only reference names available in the marking. Both `energy` and
`target_visible` must therefore be defined for this fragment. A true guard alone
does not guarantee a start: inputs, inhibitors, resource admission and selection
also matter. See [the execution phases](../concepts.md#three-execution-phases)
and Section II of [the RA-L article](https://doi.org/10.1109/LRA.2026.3754631).

## 6. Inhibitor arcs

An inhibitor arc blocks a transition when a threshold is reached:

```yaml
- name: Operate
  duration: 1.0
  inhibitor_arcs:
    Failed: 1
```

Here the transition cannot start when `Failed >= 1`. Unlike a normal input arc,
the inhibitor checks a threshold without consuming tokens from `Failed`.
Imagine Ready → Operate → Done with Failed connected to Operate by an inhibitor:
with Ready=1 and Failed=0 the inhibitor permits operation, while Failed=1 blocks
it even though the normal input is present.

An inhibitor becoming true can also stop an active execution. This is different
from probabilistic completion failure. See the runnable
[transition outcome comparison](../transition-outcomes.md).

## 7. Resources

A resource place represents a quantity, such as energy, that changes continuously
while an action executes. It is not just a token indicating the current task.
Declare resource places and their starting quantities:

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
consumes a resource and a positive rate produces it. A completed 10-second Drive
at −2.5 energy units/s consumes 25 units. The corresponding production fragment
could be a five-second recharge at +5 units/s:

```yaml
- name: Recharge
  duration: 5.0
  input_arcs: {Idle: 1}
  output_arcs: {Idle: 1}
  resource_rates: {energy: 5.0}
  resource_limits:
    energy: [0.0, energy_max]
```

At energy=75 and capacity=100 this action can add 25 units. At energy=90 the
full recharge cannot be admitted because it would exceed the upper bound.
These are alternative transition fragments, not a complete drive/recharge
scheduler. [T7](07-battery-cycle.md) builds a complete cycle, and
[T9](07-battery-resource-limits.md) explains full versus shortened charging.
Core reserves absolute resource magnitudes and applies directional checks.
Read the [implemented contract](../concepts.md#resource-admission-in-this-implementation)
before interpreting admission as a general safety guarantee.

`resource_rates` and `resource_limits` may reference numeric marking values,
which is useful for parameterized models.

## 8. Start and completion uncertainty

RAPN distinguishes an unsuccessful start attempt from failure of an action that
has already started. This lets a model represent unwanted events, such as a
sensor failing to activate or a drive failing before delivering its intended
result. Failure places can then trigger a recovery action in the same model.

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

For an otherwise selected Perceive attempt, `fire_probability: 0.95` gives a
95% chance of starting. On a rejected start, `StartFailure` gains a token, normal
inputs are not consumed and no active instance is created. Conditional on an
action reaching its completion check, `completion_probability: 0.99` gives a
99% chance of success. On unsuccessful completion, `CompletionFailure` gains a
token instead of the normal success outputs. Inputs were already consumed at
activation. These percentages are model assumptions, not a guarantee of exact
frequencies in a small set of trials.

Initialize failure places to zero in a complete model. A recovery transition
can consume a token from `CompletionFailure` and restore an appropriate task
state. An inhibitor from that failure place can prevent another nominal action
from starting. Detection and response must be modeled explicitly: a failure
output does not create recovery logic automatically. The RA-L case study also
uses modeled failure outcomes when comparing architecture reliability. The
[executable outcome examples](../transition-outcomes.md) distinguish failure,
inhibition and resource interruption without conflating them.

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

Several transitions may compete for the same tokens or available resource
budget. The selection policy determines which admissible candidates are
considered first. Under `priority`, a larger priority gives SafetyAction
precedence over NominalAction in a conflict. It does not bypass a false guard,
a missing input or a resource constraint, and it does not preempt an already
running action.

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

- `priority` - higher priority is considered first.
- `random` - uniform random selection among candidates.
- `priority_prob` - probabilistic selection weighted by transition priority.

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

Sometimes one transition represents several requests that can be served
concurrently. Multiple instances allow distinct active executions of that same
transition when enough inputs and resources remain. The global setting can be
overridden for one transition:

```yaml
allow_multiple_instances_of_same_transition: false

transitions:
  - name: ServeRequest
    allow_multiple_instances: true
```

This is useful when one RAPN transition represents multiple concurrent
instances of the same activity.

## 12. Multi-file models

A multi-file model keeps related actions together, for example mobility and
perception, while loading them into one simulator. This is useful once a single
YAML file becomes hard to navigate. A possible layout is:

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

The multi-file run prints state updates and writes its trace using the default
output settings. Its three-robot behavior differs from the minimal example.
Inspect each robot's marking instead of expecting a single `Done` value.

## 13. A compact rover example

Create the second file:

```bash
touch generated/tutorial-t4/rover.yaml
```

Save this **complete alternative model** as `generated/tutorial-t4/rover.yaml`.
It is independent of `net.yaml`. Do not append it to the minimal example.

<!-- test: rover-model -->
```yaml
rng_seed: 42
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
state update - the combination that makes RAPN useful for architecture-level
simulation.

Run the rover with a fixed seed so that the example outcome is reproducible:

```bash
rapn generated/tutorial-t4/rover.yaml --steps 100 \
  --save-trace --no-save-html-analysis --output-dir generated/tutorial-t4/rover-results
```

??? example "See the rover result"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    Step 50: time=5.00, enabled=[], active={}, marking={'Idle': 0, 'Done': 1, 'Failed': 0, 'energy': 44.99999999999993, 'energy_max': 50.0, 'distance': 9.999999999999996, 'max_speed': 2.0, '_resource_error': 0}
    Final marking: {'Idle': 0, 'Done': 1, 'Failed': 0, 'energy': 44.99999999999993, 'energy_max': 50.0, 'distance': 9.999999999999996, 'max_speed': 2.0, '_resource_error': 0}
    Trace data saved to: <checkout>/generated/tutorial-t4/rover-results/trace_rover
    ```

    With seed 42, `Done=1`, `Failed=0`, `energy=45` and `distance=10`.
    The trace is in `generated/tutorial-t4/rover-results/trace_rover/`.
    The completion probability is an input of 0.99. One successful run does not
    estimate that probability. T10 repeats this model with different parameters.

## 14. Where to go next

- [T5. Run a headless model](02-headless-config.md)
- [T6. Connect a Pygame scene](03-pygame-scene.md)
- [T10. Monte Carlo experiments](04-monte-carlo.md)
- [T11. Compare architecture campaigns](05-campaigns.md)
- [Built-in templates](../templates.md) for the five progressive example families

## Optional: draw the model (requires system Graphviz)

Install the Graphviz system program (`dot`) as described in [installation](../installation.md),
then install the Python visualization extra and draw your saved minimal model:

```bash
python -m pip install -e '.[viz]'
rapn-draw generated/tutorial-t4/net.yaml --detail-level full
```

??? example "See the drawing result"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    Generated files:
      - generated/tutorial-t4/generated/net_initial.svg
      - generated/tutorial-t4/generated/net_final.svg
    ```

    The command writes `generated/tutorial-t4/generated/net_initial.svg` and
    `net_final.svg`. Open either in a browser. This minimal net has one
    transition between Ready and Done. The directory is relative to the model
    file, unlike the explicit trace output directory used above.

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

---

[All tutorials](00-roadmap.md) - [Previous: T3. Compare architectures](10-interactive-architectures.md) - [Next: T5. Run a headless model](02-headless-config.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
