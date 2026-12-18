# Battery tutorial, part 1: driving and charging

| Part | What you will learn |
| --- | --- |
| [1. Drive and recharge](07-battery-cycle.md) | Run a model and edit a copy |
| [2. Variable rates](07-battery-variable-rates.md) | Link consumption to speed and charging to battery level |
| [3. Modular system](07-battery-modules.md) | Compose Mobility, Charging and Control |

A robot consumes energy while driving and replenishes it while charging. In this
tutorial, you will run its RAPN model, inspect the battery level over time and
compare two charging rates. You will then modify your own copy of the model.
Later parts introduce variable rates and organize the model into three modules.

![Energy falls during driving and rises during charging](../assets/battery/battery-cycle.png)

The plot comes from the executable example below. Energy and time use abstract
model units; these are illustrative parameters, not measurements from a robot.

## 1. Scope and assumptions

The robot starts with 70 energy units. Driving consumes 5 units per unit time.
At a threshold of 30, the model switches to charging and replenishes the battery
up to 100. We stop recording when the first recharge is complete.

Charger access is assumed at the end of driving. The model includes neither
navigation nor time and energy for travel to a charger. It cannot establish
whether a physical robot can safely reach a charger. The first model uses a constant
charging rate. [Part 2](07-battery-variable-rates.md) introduces a taper; neither model includes battery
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
| `drive` | Battery above 30; not charging | Decrease battery at the consumption rate | 1.0 |
| `begin_charging` | Battery at or below 30; not charging | Set `charging` to 1 | 0.1 |
| `recharge` | Charging; battery below 100 | Increase battery, capped at 100 | 1.0 |
| `charge_complete` | Charging; battery at least 100 | Clear `charging`; set `fully_recharged` | 0.1 |

Driving and recharging each repeat as needed. The simulation step is 0.1.
Guards control activation; they do not interrupt an already running action.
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

If you have not created a virtual environment yet, follow the
[virtual environment setup instructions](../installation.md#minimal-headless-environment)
to create and activate one, then return here.

All terminal commands in this tutorial run from the **top-level RAPN checkout**:
the directory containing `pyproject.toml`, `src/` and `examples/`. Do not change
into the example directory. The folder may be named `rapn-core` or
something else if you extracted a source archive.

Set the checkout path once in your terminal. For a checkout in
`git/rapn-core` inside your home directory, use:

```bash
export RAPN_ROOT=$HOME/git/rapn-core
cd "$RAPN_ROOT"
```

`$HOME` expands to your home directory. If you cloned or extracted RAPN into a
different directory, adjust this path to that checkout.

The following commands refer to this variable. It remains available in the
current terminal session; repeat the `export` when opening a new terminal.

Check the working directory and the files required by this tutorial:

<!-- test: battery-working-directory -->
```bash
cd "$RAPN_ROOT"
pwd
ls pyproject.toml examples/monte_carlo/03_battery_charging/net.yaml examples/monte_carlo/03_battery_charging/illustrate.py
```

`pwd` should print your checkout's path, and `ls` should list all three files
without a "No such file or directory" error. If a file is missing, stop here
and locate the checkout containing this example before continuing.

Activate the virtual environment created in this checkout, then install the
visualization dependencies (Bash commands):

```bash
source "$RAPN_ROOT/.venv/bin/activate"
```

```bash
cd "$RAPN_ROOT"
python -m pip install -e ".[viz]"
```

Generate both configurations and all figures:

```bash
cd "$RAPN_ROOT"
python examples/monte_carlo/03_battery_charging/illustrate.py \
  --output generated/battery-tutorial
```

No display, ROS installation or robot is required. The script runs fewer than
1,000 steps per configuration. It writes CSV data and static figures to the
chosen directory; rerunning it replaces files with the same names there.

Expected console output:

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
place. The ideal driving phase lasts `(70 - 30) / 5 = 8` time units; replenishing
70 units requires 14 or 7 units of charging time. The two short switching actions
account for the remaining 0.2 units in this example. General timing interpretation
is discussed in [simulation-step sensitivity](../time-step-sensitivity.md).

Doubling the charging rate shortens this cycle by 7 time units. It does not halve
the entire cycle: driving and switching still take time. This result follows from
the constant-rate model; it is not a prediction for a particular battery.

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
value loaded from YAML for that run; the file itself remains unchanged.

Use `--model` to select **your copy** and `--output` to keep the new results in a
separate directory:

<!-- test: battery-custom-run -->
```bash
cd "$RAPN_ROOT"
python examples/monte_carlo/03_battery_charging/illustrate.py \
  --model generated/battery-models/net_custom.yaml \
  --output generated/battery-custom
```

Expected output:

```text
Charging rate 5: cycle complete at 30.2, minimum energy 30.0
Charging rate 10: cycle complete at 23.2, minimum energy 30.0
```

Open `generated/battery-custom/battery-comparison.png` and compare it with
`generated/battery-tutorial/battery-comparison.png`. Driving now lasts 16 time
units instead of 8. Charging still starts at energy 30, so its duration is
unchanged for each charging rate. This is time until recharge, not a comparison
of distance travelled or completed tasks: neither is represented here.

## Continue to part 2

You have run the original model and changed consumption in a separate copy.
Next, [make consumption and charging rates depend on the current state](07-battery-variable-rates.md).

The figures on this page are generated by `illustrate.py` from `net.yaml`,
with step 0.1, seed 42 and a first-recharge stopping rule. They illustrate this
model; no paper experiment data is used.

## Optional network replay

The [second replay example](06-trace-animation.md#a-second-example-battery-state)
records 152 steps from this model and stops after the first charging cycle.
It shows all four transitions looping through `idle`. A phase diagram explains
control stages; it is not the RAPN topology. A battery plot shows a marking
variable updated by actions, not a declared resource limit. This optional
workflow does not change the simulations or results above.
