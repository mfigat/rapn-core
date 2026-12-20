# T8. Variable energy rates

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

| Tutorial | What you will learn |
| --- | --- |
| [T7. Drive and recharge](07-battery-cycle.md) | Run a model and edit a copy |
| [T8. Variable energy rates](07-battery-variable-rates.md) | Link consumption to speed and charging to battery level |
| [T12. Build a modular model](07-battery-modules.md) | Compose Mobility, Charging and Control |

Complete [T7. Drive and recharge](07-battery-cycle.md#3-run-the-example) first: keep the same
checkout, `RAPN_ROOT` and active environment with the `viz` dependencies.

In [T7. Drive and recharge](07-battery-cycle.md#6-make-your-own-copy-and-change-consumption), you changed one constant: the robot consumed 2.5 energy units
per unit of driving time instead of 5. Within each phase, the rate remained
constant, so the battery plot consisted of straight segments.

We will now build a separate model in which **rates are calculated from the
current state at every simulation step**. This extension starts from the original
`net.yaml`; it does not carry over the consumption value 2.5 from `net_custom.yaml`.
Your previous files and results remain available for comparison.

## What stays the same, and what changes?

The four transitions and their token connections stay the same: drive, begin
charging, recharge and complete. Initial energy remains 70, the charging
threshold is 30, capacity is 100 and the simulation step is 0.1. Charger access
is still assumed, without modelling the journey to a charger.

| Part of the model | Earlier example | Extended example |
| --- | --- | --- |
| Driving speed | Not represented | Starts at 1 and changes to 2 after four units of driving time |
| Energy consumption | A fixed `battery_consumption_rate` | Calculated from the current speed |
| Charging | A fixed rate throughout recharge | A rate that decreases as the battery fills |
| Experiment | Compare charging rates 5 and 10 | Compare constant speed with changing speed, using the same charging rule |

## Driving: calculate consumption from speed

We remove the constant `battery_consumption_rate` and introduce two coefficients:
`base_consumption: 1.0` and `speed_cost: 2.0`. During driving, the model calculates:

```text
consumption_rate = base_consumption + speed_cost * speed * speed
battery = battery - consumption_rate * dt
```

The first term represents a constant demand while driving. The second makes
consumption increase with the square of speed. With the supplied values:

| Speed | Consumption rate | Energy removed in one step (`dt = 0.1`) |
| --- | --- | --- |
| 1 | `1 + 2 * 1 * 1 = 3` | 0.3 |
| 2 | `1 + 2 * 2 * 2 = 9` | 0.9 |

Three parameters define the speed profile: `speed_initial: 1.0`,
`speed_after_switch: 2.0` and `speed_switch_time: 4.0`. A new variable,
`drive_elapsed`, accumulates time spent driving. Before it reaches 4, the model
selects the initial speed; afterwards it selects the later speed. Consequently,
the energy curve becomes steeper during the same run. The speed change takes
effect on a simulation update, rather than at an independently resolved event.

`speed` and `consumption_rate` store the current calculated values for inspection
in the trace. When charging begins, both are set to zero: this example accounts
for consumption during driving only.

## Charging: reduce the rate as the battery fills

Previously, `battery_charging_rate` was the actual constant charging rate. In
this model it is a **nominal rate**, multiplied by a factor calculated from the
current battery level:

```text
charge_rate = battery_charging_rate * max(minimum_charge_fraction, 1 - battery / battery_max_capacity)
battery = min(battery_max_capacity, battery + charge_rate * dt)
```

Here `battery / battery_max_capacity` is the filled fraction. As that fraction
increases, `1 - battery / battery_max_capacity` decreases. With nominal rate 10,
capacity 100 and `minimum_charge_fraction: 0.2`, we get:

| Current energy | Charging factor | Actual charging rate |
| --- | --- | --- |
| 30 | 0.7 | 7 |
| 60 | 0.4 | 4 |
| 80 | 0.2 | 2 |
| 90 | 0.2 (the minimum factor) | 2 |

The charging curve should therefore flatten as the battery fills. Above energy
80, the rate stays at 2. This positive minimum lets the model reach full charge
in finite time; the final `min(...)` prevents an update from exceeding capacity.
`charge_rate` records the calculated rate and is cleared when charging completes.

These functions illustrate how to express state-dependent behaviour in RAPN.
They are not calibrated motor or electrochemical models. All quantities use
abstract model units; acceleration, battery chemistry and charging losses are
omitted. The extension changes the model equations, not the RAPN engine.

## See the two rate functions

![Consumption increases with speed; charging decreases with stored energy](../assets/battery/battery-rate-functions.png)

These plots show the equations above evaluated using the supplied model
parameters. They are function plots, not simulation traces or measured data.
The speed dependence changes the slope of discharge; the energy dependence
changes the slope of recharge.

## Create `net_extended.yaml`

From the same top-level checkout as in [T7. Drive and recharge](07-battery-cycle.md#3-run-the-example),
create another copy of the original model:

<!-- test: battery-extended-copy -->
```bash
cd "$RAPN_ROOT"
mkdir -p generated/battery-models
cp examples/monte_carlo/03_battery_charging/net.yaml \
  generated/battery-models/net_extended.yaml
```

Open `generated/battery-models/net_extended.yaml`. Replace its **entire contents**
with the complete model below and save it. This avoids ambiguity about which
`action_updates` block belongs to which transition. A ready-to-run copy is also
included at `examples/monte_carlo/03_battery_charging/net_extended.yaml`.

<!-- test: battery-extended-model -->
```yaml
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

## How the YAML executes these rules

`drive_elapsed` records time spent driving, not total simulation time. Initially
`speed` is zero. During driving, `speed_initial` is selected until the driving
clock reaches `speed_switch_time`; later updates select `speed_after_switch`.
The supplied values describe speed 1 for the first four driving time units and
speed 2 afterwards.

Within `drive.action_updates`, expressions are evaluated in the listed order:
first speed, then consumption rate, then battery level, and finally the driving
clock. The battery calculation therefore uses the newly calculated rate.
In `recharge`, the rate is evaluated from the current battery level before that
step's energy increment. Preserve this order when editing the model.

`begin_charging` sets speed and consumption to zero. `charge_complete` clears the
reported charging rate. The model still uses explicit marking updates, rather
than automatic resource limits. The script stops after the first cycle; the
extended model does not reset `drive_elapsed` for a new mission.

## Run your extended model

<!-- test: battery-extended-run -->
```bash
cd "$RAPN_ROOT"
python examples/monte_carlo/03_battery_charging/extended.py \
  --model generated/battery-models/net_extended.yaml \
  --output generated/battery-extended
```

The script runs four configurations and overlays them in one figure. Colours
and line styles identify the same configuration in all three panels.

| Configuration | Speed during driving | Consumption rate during driving |
| --- | --- | --- |
| `constant-speed` | 1 throughout | 3 |
| `constant-speed-1.5` | 1.5 throughout | 5.5 |
| `constant-speed-2` | 2 throughout | 9 |
| `changing-speed` | 1 for the first four driving time units, then 2 | 3, then 9 |

For the three constant-speed runs, the script sets both `speed_initial` and
`speed_after_switch` to the selected speed in memory. The changing-speed run
uses your YAML file unchanged. These overrides do not modify the file.

All four use the same initial battery level, threshold, capacity and tapered
charging rule, including the nominal charging rate from your YAML file (10 in
the supplied model). This keeps the comparison focused on the driving profile.

The script writes one CSV trace per configuration, named as in the table,
plus `summary.csv` and `battery-extended.png`. Existing files with these names
in the output folder are replaced on rerun.

??? example "See expected terminal output"

    ```text
    constant-speed: charging at 14.1, cycle complete at 37.2, minimum energy 28.0
    constant-speed-1.5: charging at 8.1, cycle complete at 32.2, minimum energy 26.0
    constant-speed-2: charging at 5.1, cycle complete at 29.2, minimum energy 25.0
    changing-speed: charging at 8.1, cycle complete at 32.2, minimum energy 22.0
    ```

![Battery energy, driving speed and signed energy rate for four speed profiles](../assets/battery/battery-extended.png)

## Read the result

Open `generated/battery-extended/battery-extended.png`:

1. The three constant-speed runs show progressively steeper energy decline.
   In the changing-speed run, the decline steepens after four driving time units.
2. During charging, the curve gradually flattens as the charging rate decreases.
3. The lower panel reports the rate used by the latest action update: negative
   for consumption, positive for charging. At switching and completion boundaries
   it can differ from a derivative estimated between adjacent observations.

The minimum energy is below 30 in all four configurations. Guards are checked when
an action starts; an already running one-unit driving action continues to its
end. The observation grid and floating-point comparisons also affect behaviour
close to a threshold. Do not interpret 30 as a hard lower bound, or the listed
times as exact continuous-time event times.

Compared with constant speed 1, the changing-speed case starts charging sooner
and from a lower energy level.
Its earlier cycle completion does **not** establish better mission performance:
no distance, payload or completed task is measured. The experiment demonstrates
state-dependent execution and rates. A fair mission comparison would need a
common task and an additional measure such as delivered items or distance.

For a second exercise, change `speed_after_switch: 2.0` to `1.5` in your
`net_extended.yaml`, save, and rerun into `generated/battery-extended-speed15`.
The later driving consumption should become `1 + 2 * 1.5 * 1.5 = 5.5`.
Inspect the `speed` and `consumption_rate` columns in `changing-speed.csv` to
check that your edit took effect. Keep the original result directory for comparison.

The constant-speed-1.5 and changing-speed runs both report completion at 32.2,
even though their energy traces differ. Recharging uses one-unit actions and
completion is observed on the simulation grid, so equal reported completion
times do not imply identical charging trajectories.

## Continue to T12

You now have a single-file model with variable rates. Next,
[organize the same behaviour into Mobility, Charging and Control](07-battery-modules.md).

The four-configuration simulation figure is generated by `extended.py` from
`net_extended.yaml`, with step 0.1, seed 42 and a first-recharge stopping rule.
The rate-function figure is generated by `draw_structure.py` using the same
YAML parameters.

---

[All tutorials](00-roadmap.md) | [Previous: T7. Drive and recharge](07-battery-cycle.md) | [Next: T9. Resource limits and admission](07-battery-resource-limits.md)
