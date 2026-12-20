# T12. Build a modular model

**Build (Expert)** | [All 15 tutorials and learning paths](00-roadmap.md)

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

| Tutorial | What you will learn |
| --- | --- |
| [T7. Drive and recharge](07-battery-cycle.md) | Run a model and edit a copy |
| [T8. Variable energy rates](07-battery-variable-rates.md) | Link consumption to speed and charging to battery level |
| [T12. Build a modular model](07-battery-modules.md) | Compose Mobility, Charging and Control |

The robot system is described by **one RAPN net**. In this part you will
decompose that net into three smaller RAPN subnets, called modules: Mobility,
Charging and Control. Each module groups a specific responsibility and has its
own file; together, the modules define the same system-wide net as in T8.

Keep the
[T7. Drive and recharge](07-battery-cycle.md#3-run-the-example) active and the
[T8. Variable energy rates](07-battery-variable-rates.md) open for reference.
We will reorganize its four transitions without changing their equations.

## 1. Decide what each module owns

![One RAPN net decomposed into Mobility, Charging and Control subnets with a shared marking](../assets/battery/battery-system.svg)

The outer frame represents the single RAPN net describing the robot system.
The three inner boxes represent its subnets. The two-way arrows indicate that
these subnets read and update the shared marking; they are explanatory links,
rather than Petri-net arcs. The modules share the `idle` place and the resource
variables declared in `net.yaml`. Loading that file combines their definitions
into one net, executed by one simulator.

| File | Responsibility | Transitions |
| --- | --- | --- |
| `net.yaml` | Assemble modules and initialize shared state and parameters | None |
| `mobility.yaml` | Select speed and consume energy while driving | `drive` |
| `charging.yaml` | Replenish energy using the tapered rate | `recharge` |
| `control.yaml` | Switch mode and report completion | `begin_charging`, `charge_complete` |

Mobility reads `charging` and reduces `battery`; Charging reads `charging` and
increases `battery`. Control observes `battery`, changes `charging`, and sets
`fully_recharged`. It also clears the reported speed and rates at mode changes.
Every transition acquires and returns the shared `idle` token, so driving and
charging actions do not run at the same time.

This decomposition makes the structure of one RAPN net easier to read. For
larger models, it lets you inspect or extend one subnet without searching a
large file. Splitting files does not isolate variables: names remain shared
across the system and transition names must be unique. Keep discharging inside
Mobility because it is an effect of `drive`, rather than introducing a separate
concurrent action that would need synchronization.

## 2. Create the directory and four empty files

Use the terminal and `RAPN_ROOT` from T7. If this is a new terminal, repeat
its path setup and environment activation first.

<!-- test: battery-modular-directory -->
```bash
cd "$RAPN_ROOT"
mkdir -p generated/battery-models/modular
```

<!-- test: battery-modular-create-files -->
```bash
cd "$RAPN_ROOT"
touch generated/battery-models/modular/net.yaml \
  generated/battery-models/modular/mobility.yaml \
  generated/battery-models/modular/charging.yaml \
  generated/battery-models/modular/control.yaml
```

`touch` creates missing files but leaves existing contents intact. Save any
previous work elsewhere before replacing it in the following steps. Your layout is:

```text
modular/
    net.yaml
    mobility.yaml
    charging.yaml
    control.yaml
```

Use the supplied values from T8 for this exercise. If you tried speed 1.5,
keep that variant separately; the reference comparison uses speed 1 followed by 2.

## 3. Assemble the system: `net.yaml`

Open `generated/battery-models/modular/net.yaml` in your editor. For Nano:

```bash
nano "$RAPN_ROOT/generated/battery-models/modular/net.yaml"
```

Copy the simulation settings and the complete `marking:` block from
`net_extended.yaml`. Do not copy its `transitions:` block. Add the three
`includes` entries shown below. Paths in `includes` are resolved relative to
`net.yaml`, not relative to the terminal. Keep the initial values here rather
than repeating them in each module.

Your file should match the complete block below. You may paste it directly.
Use spaces rather than tabs. In Nano, save with **Ctrl+O**, **Enter**, then
exit with **Ctrl+X**. Keep the original single-file model unchanged.

<!-- test: battery-modular-main -->
```yaml
# Assemble one model; paths are relative to this file.
includes:
- mobility.yaml
- charging.yaml
- control.yaml
# Simulation step in abstract time units.
delta_t: 0.1
selection_policy: priority
# Do not start overlapping instances of the same transition.
allow_multiple_instances_of_same_transition: false

# Initial tokens, state variables and configurable parameters.
marking:
  idle: 1  # One shared token serializes driving and charging actions.
  battery: 70.0  # Initial energy; abstract units, not measured battery data.
  battery_charging_rate: 10.0  # Nominal rate, scaled during recharge.
  battery_max_capacity: 100.0  # Upper clamp used in the recharge expression.
  battery_min_capacity: 30.0  # Activation threshold, not a hard lower bound.
  charging: 0  # Mode flag: 0 for driving, 1 for charging.
  fully_recharged: 0  # The example runner stops when this becomes 1.

  # Speed profile and accumulated driving time.
  speed: 0.0  # Current speed; selected by drive updates, zero while charging.
  speed_initial: 1.0  # Speed before the switch.
  speed_after_switch: 2.0  # Speed after the switch.
  speed_switch_time: 4.0  # Switch after four units spent driving.
  drive_elapsed: 0.0  # Updated only by drive; not reset in this first-cycle example.

  # Driving demand = base_consumption + speed_cost * speed squared.
  base_consumption: 1.0
  speed_cost: 2.0

  # Calculated rates, recorded in the CSV traces.
  consumption_rate: 0.0
  charge_rate: 0.0
  minimum_charge_fraction: 0.2  # Keep charging at least at 20% of nominal rate.
```

## 4. Define Mobility: `mobility.yaml`

Open `generated/battery-models/modular/mobility.yaml` in your editor. For Nano:

```bash
nano "$RAPN_ROOT/generated/battery-models/modular/mobility.yaml"
```

Start with `transitions:`. Copy only the entry beginning at `- name: drive`,
including its duration, arcs, guard and all action updates. Stop before
`begin_charging`. Keep the update order: speed, consumption rate, battery and
driving clock. The expressions use the shared marking initialized by `net.yaml`.

Your file should match the complete block below. You may paste it directly.
Use spaces rather than tabs. In Nano, save with **Ctrl+O**, **Enter**, then
exit with **Ctrl+X**. Keep the original single-file model unchanged.

<!-- test: battery-modular-mobility -->
```yaml
# Included fragment: shared state is initialized in net.yaml.
transitions:

# Repeat one-unit driving actions while the activation guard allows them.
- name: drive
  duration: 1.0  # Action duration; updates use smaller simulation steps.
  # Take the shared idle token at activation; return it on completion.
  input_arcs:
    idle: 1
  output_arcs:
    idle: 1
  # Checked at activation; crossing the threshold does not interrupt this action.
  guard: battery > battery_min_capacity and not charging
  action_updates:
    # Updates run in this order; later expressions see earlier results.
    speed: speed_initial if drive_elapsed < speed_switch_time else speed_after_switch
    consumption_rate: base_consumption + speed_cost * speed * speed
    # dt is the current update duration: rate multiplied by time gives energy.
    battery: battery - consumption_rate * dt
    drive_elapsed: drive_elapsed + dt
    charge_rate: '0'
```

## 5. Define Charging: `charging.yaml`

Open `generated/battery-models/modular/charging.yaml` in your editor. For Nano:

```bash
nano "$RAPN_ROOT/generated/battery-models/modular/charging.yaml"
```

Start with `transitions:`. Copy only the `recharge` entry. It computes the rate
from the current battery level and then applies that rate during the update.
Do not put the mode-switching transitions in this file; they belong to Control.

Your file should match the complete block below. You may paste it directly.
Use spaces rather than tabs. In Nano, save with **Ctrl+O**, **Enter**, then
exit with **Ctrl+X**. Keep the original single-file model unchanged.

<!-- test: battery-modular-charging -->
```yaml
# Included fragment: shared state is initialized in net.yaml.
transitions:

# Repeat charging actions until capacity is reached.
- name: recharge
  duration: 1.0  # Action duration; updates use smaller simulation steps.
  # Take the shared idle token at activation; return it on completion.
  input_arcs:
    idle: 1
  output_arcs:
    idle: 1
  guard: charging and battery < battery_max_capacity
  action_updates:
    # Compute the rate from energy BEFORE this update, with a positive floor.
    charge_rate: battery_charging_rate * max(minimum_charge_fraction, 1 - battery / battery_max_capacity)
    # Apply the newly computed rate and clamp the resulting energy to capacity.
    battery: min(battery_max_capacity, battery + charge_rate * dt)

```

## 6. Define Control: `control.yaml`

Open `generated/battery-models/modular/control.yaml` in your editor. For Nano:

```bash
nano "$RAPN_ROOT/generated/battery-models/modular/control.yaml"
```

Start with `transitions:`. Copy `begin_charging` and `charge_complete`, in that
order. The first enables charging and clears driving indicators; the second
ends charging and raises the completion flag. Control owns these mode changes,
while Mobility and Charging implement the actions within each mode.

Your file should match the complete block below. You may paste it directly.
Use spaces rather than tabs. In Nano, save with **Ctrl+O**, **Enter**, then
exit with **Ctrl+X**. Keep the original single-file model unchanged.

<!-- test: battery-modular-control -->
```yaml
# Included fragment: shared state is initialized in net.yaml.
transitions:

# Switch mode after driving ends; no travel to a charger is represented.
- name: begin_charging
  duration: 0.1
  # Take the shared idle token at activation; return it on completion.
  input_arcs:
    idle: 1
  output_arcs:
    idle: 1
  guard: battery <= battery_min_capacity and not charging
  action_updates:
    charging: '1'
    speed: '0'
    consumption_rate: '0'

# Signal completion and clear the reported charging rate.
- name: charge_complete
  duration: 0.1
  # Take the shared idle token at activation; return it on completion.
  input_arcs:
    idle: 1
  output_arcs:
    idle: 1
  guard: charging and battery >= battery_max_capacity
  action_updates:
    charging: '0'
    fully_recharged: '1'
    charge_rate: '0'
```

## 7. Check your saved files

<!-- test: battery-modular-check-files -->
```bash
cd "$RAPN_ROOT"
for file in net.yaml mobility.yaml charging.yaml control.yaml; do
  if test -s "generated/battery-models/modular/$file"; then
    echo "Ready: $file"
  else
    echo "Missing or empty: $file"
  fi
done
```

Expect `Ready:` for all four files. If one is missing or empty, return to its
editing step. Check that the three included filenames match exactly and that
each of the four transitions appears only once. The next step checks that RAPN
can load the assembled model. The module fragments are not standalone models.

## 8. Run the system

Pass the main file to the same comparison script used in T8:

<!-- test: battery-modular-run -->
```bash
cd "$RAPN_ROOT"
python examples/monte_carlo/03_battery_charging/extended.py \
  --model generated/battery-models/modular/net.yaml \
  --output generated/battery-modular
```

The four completion times should remain 37.2, 32.2, 29.2 and 32.2. Open
`generated/battery-modular/battery-extended.png` to compare the four configurations.
A reference copy of these modules is included at
`examples/monte_carlo/03_battery_charging/modular/`.

??? example "See expected terminal output"

    ```text
    constant-speed: charging at 14.1, cycle complete at 37.2, minimum energy 28.0
    constant-speed-1.5: charging at 8.1, cycle complete at 32.2, minimum energy 26.0
    constant-speed-2: charging at 5.1, cycle complete at 29.2, minimum energy 25.0
    changing-speed: charging at 8.1, cycle complete at 32.2, minimum energy 22.0
    ```

    Open `generated/battery-modular/battery-extended.png`. The next comparison
    checks all recorded values, not just these rounded console summaries.

## 9. Verify that decomposition preserved the results

Generate a fresh reference from the supplied single-file model, independently
of any edits made during earlier exercises:

<!-- test: battery-modular-reference -->
```bash
cd "$RAPN_ROOT"
python examples/monte_carlo/03_battery_charging/extended.py \
  --model examples/monte_carlo/03_battery_charging/net_extended.yaml \
  --output generated/battery-reference
```

Compare the summary and the complete recorded traces:

<!-- test: battery-modular-diff -->
```bash
cd "$RAPN_ROOT"
for file in summary.csv constant-speed.csv constant-speed-1.5.csv constant-speed-2.csv changing-speed.csv; do
  diff -u "generated/battery-reference/$file" "generated/battery-modular/$file"
done
```

No output means the CSV files match exactly. If differences are printed, check
the copied parameters and equations. Grouping transitions by module changes their
order in the assembled list; for this model the guards and shared token keep
the recorded behaviour identical, as checked for all four configurations. Do not
assume arbitrary regrouping preserves behaviour in models with competing enabled
transitions: always rerun an equivalence check.

You have decomposed the model by responsibility while preserving its recorded
behaviour. This is an organization and regression check, not additional physical
validation. Continue with [Monte Carlo](04-monte-carlo.md) for larger experiments.

## Regenerate the explanatory diagrams

The system diagram describes the module structure; it is not a Petri-net graph.
Regenerate it and the T8 rate-function plot with:

```bash
cd "$RAPN_ROOT"
python examples/monte_carlo/03_battery_charging/draw_structure.py \
  --output generated/battery-diagrams
```

The diagram labels describe the supplied modules, and the function plot reads
parameters from `net_extended.yaml`. To update the website figures after checking
them, copy `battery-system.svg` and `battery-rate-functions.png` to
`docs/assets/battery/`.

---

[All tutorials](00-roadmap.md) | [Previous: T11. Compare architecture campaigns](05-campaigns.md) | [Next: T13. One model, three workflows](11-shared-model.md)
