# T7. Drive and recharge

**Explore (Intermediate)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Isolate the rover’s drive/recharge subsystem, measure one cycle and change a consumption parameter. The values are illustrative rather than identical to the T2 mission budget.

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

This lesson creates graphical reports. Install the optional dependencies once
in that environment:

```bash
python -m pip install -e '.[viz]'
```

The activation check prints `RAPN environment: ready`. Unless a step explicitly
changes directories, keep this terminal in **`$RAPN_ROOT`**. Code blocks labelled
YAML are file contents, not terminal commands. Run command blocks in order.
Reusing a result directory may replace its files. Choose a new output directory
to preserve an earlier run.

| Tutorial | What you will learn |
| --- | --- |
| [T7. Drive and recharge](07-battery-cycle.md) | Run a model and edit a copy |
| [T8. Variable energy rates](07-battery-variable-rates.md) | Link consumption to speed and charging to battery level |
| [T12. Build a modular model](07-battery-modules.md) | Compose Mobility, Charging and Control |

A robot consumes energy while driving and replenishes it while charging. In this
tutorial, you will run its RAPN model, inspect the battery level over time and
compare two charging rates. You will then modify your own copy of the model.
Later parts introduce variable rates and organize the model into three modules.


![Battery state and enabled transitions during driving and charging](../assets/showcase/battery-replay.png){ .rapn-animation data-animation="battery-replay.gif" loading="lazy" decoding="async" width="960" height="540" }


*Recorded baseline: driving lowers the battery from 70 to 30. Charging raises it to 100. [T15](06-trace-animation.md#a-second-example-battery-state) shows how to render this trace.*

![Energy falls during driving and rises during charging](../assets/battery/battery-cycle.png)

The plot comes from the executable example below. Energy and time use abstract
model units. These are illustrative parameters, not measurements from a robot.

## 1. Scope and assumptions

The robot starts with 70 energy units. Driving consumes 5 units per unit time.
At a threshold of 30, the model switches to charging and replenishes the battery
up to 100. We stop recording when the first recharge is complete.

Charger access is assumed at the end of driving. The model includes neither
navigation nor time and energy for travel to a charger. It cannot establish
whether a physical robot can safely reach a charger. The first model uses a constant
charging rate. [T8. Variable energy rates](07-battery-variable-rates.md) introduces a taper. Neither model includes battery
chemistry or losses.

This is a deterministic example. A fixed seed of 42 is supplied for explicit
configuration, but no random durations or outcomes are used. Repeating an
identical configuration does not provide additional statistical evidence.

## 2. Understand the model

![Four conceptual phases: drive, begin charging, recharge and complete](../assets/battery/battery-phases.svg)

The arrows show the order of phases in the first cycle. This is a conceptual
diagram, rather than a Petri-net graph.
The executable net has one shared `idle` place. Each transition consumes its
single token and returns it on completion, serializing the actions.

| Transition | Activation condition | Effect during execution | Duration |
| --- | --- | --- | --- |
| `drive` | Battery above 30. Not charging | Decrease battery at the consumption rate | 1.0 |
| `begin_charging` | Battery at or below 30. Not charging | Set `charging` to 1 | 0.1 |
| `recharge` | Charging. Battery below 100 | Increase battery, capped at 100 | 1.0 |
| `charge_complete` | Charging. Battery at least 100 | Clear `charging`. Set `fully_recharged` | 0.1 |

Driving and recharging each repeat as needed. The simulation step is 0.1.
Guards control activation. They do not interrupt an already running action.
Consequently, a different consumption rate or action duration may cause the
battery to pass below the threshold before the action ends. The threshold is
not a guaranteed lower bound for arbitrary parameters.

The existing model represents battery energy as a marking variable updated by
`action_updates`, including an explicit upper clamp during recharge:

```yaml
action_updates:
  battery: "min(battery_max_capacity, battery + battery_charging_rate * dt)"
```

This demonstrates explicit state updates. It does not use RAPN's separate
`resource_rates` and `resource_limits` mechanisms or automatic resource-bound
handling. See [resource-aware execution](../examples.md#resource-aware-execution-with-html-analysis)
for that complementary example.

Read the complete model in
[`net.yaml`](https://github.com/mfigat/rapn-core/blob/main/examples/monte_carlo/03_battery_charging/net.yaml)
(or open the same path in your local checkout).

## 3. Run the example

Use the terminal and `.venv` environment from **Before you start**.
Check the working directory and required files:

<!-- test: battery-working-directory -->
```bash
cd "$RAPN_ROOT"
pwd
ls pyproject.toml examples/monte_carlo/03_battery_charging/net.yaml examples/monte_carlo/03_battery_charging/illustrate.py
```

`pwd` should print your checkout path. `ls` should list all three files. If either
check fails, correct `RAPN_ROOT` before continuing. Stay in the checkout root.

Generate both configurations and all figures:

```bash
cd "$RAPN_ROOT"
python examples/monte_carlo/03_battery_charging/illustrate.py \
  --output generated/battery-tutorial
```

No display, ROS installation or robot is required. The script runs fewer than
1,000 steps per configuration. It writes CSV data and static figures to the
chosen directory. Rerunning it replaces files with the same names there.

??? example "See expected terminal output"

    ```text
    Charging rate 5: cycle complete at 22.2, minimum energy 30.0
    Charging rate 10: cycle complete at 15.2, minimum energy 30.0
    ```

Open `generated/battery-tutorial/battery-cycle.png`. The upper panel shows the
battery level and the lower panel shows the `charging` flag. The flag clears
when the cycle is complete.

## 4. Compare charging rates

![Two simulated battery traces with charging rates 5 and 10](../assets/battery/battery-comparison.png)

Both configurations use initial energy 70, driving consumption rate 5, threshold
30, capacity 100 and step 0.1. Only the charging rate changes.

| Charging rate | First observation of charging | First observation of cycle completion | Final energy |
| --- | --- | --- | --- |
| 5 | 8.1 | 22.2 | 100 |
| 10 | 8.1 | 15.2 | 100 |

These are simulator observation times from `summary.csv`, rounded to one decimal
place. The ideal driving phase lasts `(70 - 30) / 5 = 8` time units. Replenishing
70 units requires 14 or 7 units of charging time. The two short switching actions
account for the remaining 0.2 units in this example. General timing interpretation
is discussed in [simulation-step sensitivity](../time-step-sensitivity.md).

Doubling the charging rate shortens this cycle by 7 time units. It does not halve
the entire cycle: driving and switching still take time. This result follows from
the constant-rate model. It is not a prediction for a particular battery.

## 5. Inspect and modify the experiment

The generated files are:

- `trace-charge-5.csv` and `trace-charge-10.csv`: time, battery level, charging
  flag and completion flag at each observation, including the initial state.
- `summary.csv`: rates, observation times, minimum and final energy.
- `battery-cycle.png`: one cycle and its charging flag.
- `battery-comparison.png`: the two configurations.
- `battery-phases.svg`: the conceptual diagram.

## 6. Make your own copy and change consumption

Keep the original model unchanged. Stay in the checkout verified in
[section 3](#3-run-the-example). If you opened a new terminal or changed directories,
repeat its `export`, `cd`, `pwd` and `ls` checks and activate the environment again.
Create a working folder and copy the model. The commands below use Bash
(Linux, macOS, or Git Bash / WSL on Windows):

<!-- test: battery-copy -->
```bash
cd "$RAPN_ROOT"
mkdir -p generated/battery-models
cp examples/monte_carlo/03_battery_charging/net.yaml \
  generated/battery-models/net_custom.yaml
```

Run the copy command once to create your working file. For subsequent edits,
use that file directly: running `cp` again would replace your changes with the
original model.

Open `generated/battery-models/net_custom.yaml` in your text editor. In the
`marking:` section near the beginning, find this line:

```yaml
  battery_consumption_rate: 5.0
```

Replace it with the following line, preserving the two spaces before the name:

```yaml
  battery_consumption_rate: 2.5
```

Save the file. This halves the energy consumed per unit of driving time. Leave
all other values unchanged.

We will repeat the earlier comparison of charging rates 5 and 10 using your
lower consumption rate. For each run, `illustrate.py` loads your model and sets
`battery_charging_rate` to one of these two values in memory. This overrides the
value loaded from YAML for that run. The file itself remains unchanged.

Use `--model` to select **your copy** and `--output` to keep the new results in a
separate directory:

<!-- test: battery-custom-run -->
```bash
cd "$RAPN_ROOT"
python examples/monte_carlo/03_battery_charging/illustrate.py \
  --model generated/battery-models/net_custom.yaml \
  --output generated/battery-custom
```

??? example "See expected terminal output"

    ```text
    Charging rate 5: cycle complete at 30.2, minimum energy 30.0
    Charging rate 10: cycle complete at 23.2, minimum energy 30.0
    ```

Open `generated/battery-custom/battery-comparison.png` and compare it with
`generated/battery-tutorial/battery-comparison.png`. Driving now lasts 16 time
units instead of 8. Charging still starts at energy 30, so its duration is
unchanged for each charging rate. This is time until recharge, not a comparison
of distance travelled or completed tasks: neither is represented here.

## Continue to T8

You have run the original model and changed consumption in a separate copy.
Next, [make consumption and charging rates depend on the current state](07-battery-variable-rates.md).

The figures on this page are generated by `illustrate.py` from `net.yaml`,
with step 0.1, seed 42 and a first-recharge stopping rule. They illustrate this
model. No paper experiment data is used.

## Optional network replay

The [second replay example](06-trace-animation.md#a-second-example-battery-state)
records 152 steps from this model and stops after the first charging cycle.
It shows all four transitions looping through `idle`. A phase diagram explains
control stages. It is not the RAPN topology. A battery plot shows a marking
variable updated by actions, not a declared resource limit. This optional
workflow does not change the simulations or results above.

---

[All tutorials](00-roadmap.md) - [Previous: T6. Connect a Pygame scene](03-pygame-scene.md) - [Next: T8. Variable energy rates](07-battery-variable-rates.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
