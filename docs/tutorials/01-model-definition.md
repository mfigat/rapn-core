# T4. Define a model

**Explore (Intermediate)** | [All 15 tutorials and learning paths](00-roadmap.md)

## Before you start

Open a **terminal** (Bash on Linux/macOS, or WSL on Windows). Use Python 3.10+
and a source checkout of RAPN Core; a wheel alone does not include these repository
examples. Replace the first path if your checkout is elsewhere. Run this block
at the start of each new terminal session:

```bash
cd "$HOME/git/rapn-core"
export RAPN_ROOT="$PWD"
source "$RAPN_ROOT/.venv-review/bin/activate"
python -c "import rapn; print('RAPN environment: ready')"
```

??? info "First visit: create the environment before activating it"

    If `.venv-review/bin/activate` does not exist, run the following from the
    checkout, then repeat the activation block above. Installation needs internet
    access. Use `.venv-review` for execution; a docs-only environment is insufficient.

    ```bash
    python3 -m venv .venv-review
    source .venv-review/bin/activate
    python -m pip install -e '.[dev,viz,pygame]'
    python -m pip check
    ```

    Expected final line: `No broken requirements found.` Installation progress
    and versions vary. See [installation](../installation.md) for platform details.

The activation check prints `RAPN environment: ready`. Unless a step explicitly
changes directories, keep this terminal in **`$RAPN_ROOT`**. Code blocks labelled
YAML are file contents, not terminal commands. Run command blocks in order;
reusing a result directory may replace its files. Choose a new output directory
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
```

Open your text editor, create `generated/tutorial-t4/net.yaml`, paste the complete
model below and save it. Sections 2-12 illustrate individual fields and fragments;
do not paste them all into the minimal file.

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

    `Execute` consumes `Ready` and completes once. The final marking is
    `Ready=0, Done=1`. The terminal reports the trace directory
    `generated/tutorial-t4/results/trace_net/`. Open `step_log.csv` there to
    inspect the marking; intermediate log lines depend on the trace settings.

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

- `priority` - higher priority is considered first;
- `random` - uniform random selection among candidates;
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

The multi-file run prints state updates and writes its trace using the default
output settings. Its three-robot behavior differs from the minimal example;
inspect each robot's marking instead of expecting a single `Done` value.

## 13. A compact rover example

Save this **complete alternative model** as `generated/tutorial-t4/rover.yaml`.
It is independent of `net.yaml`; do not append it to the minimal example.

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

    With seed 42, `Done=1`, `Failed=0`, `energy=45` and `distance=10`.
    The trace is in `generated/tutorial-t4/rover-results/trace_rover/`.
    The completion probability is an input of 0.99; one successful run does not
    estimate that probability. T10 repeats this model with different parameters.

## 14. Where to go next

- [T5. Run a headless model](02-headless-config.md)
- [T6. Connect a Pygame scene](03-pygame-scene.md)
- [T10. Monte Carlo experiments](04-monte-carlo.md)
- [T11. Compare architecture campaigns](05-campaigns.md)
- [Built-in templates](../templates.md) for the five progressive example families

## Optional: draw the model (requires system Graphviz)

Install the Graphviz system program (`dot`) as described in [installation](../installation.md), then draw your saved minimal model:

```bash
rapn-draw generated/tutorial-t4/net.yaml --detail-level full
```

??? example "See the drawing result"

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

[All tutorials](00-roadmap.md) | [Previous: T3. Compare architectures](10-interactive-architectures.md) | [Next: T5. Run a headless model](02-headless-config.md)
