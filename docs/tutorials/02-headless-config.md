# T5. Run a headless model

**Explore (Intermediate)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Execute rover task fragments without a window, control trace size and inspect state/action reports. Then apply the same commands to the repeated mission from T2.


![A recorded headless mission with task state and energy](../assets/showcase/mission-replay.png){ .rapn-animation data-animation="mission-replay.gif" loading="lazy" decoding="async" width="960" height="540" }


*Where this workflow leads: a recorded resource-accounting mission, rendered from its trace. [T15](06-trace-animation.md) provides the exact model and replay commands.*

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

Headless means that the model executes without a graphical scene. It still
prints state changes and can save traces and interactive HTML reports. This
workflow lets you inspect the model before moving to Pygame or Monte Carlo.
Here we run an existing resource model twice: each Work execution transfers one
token from Ready to Done and consumes energy.

## 1. Directory layout

Create an independent exercise directory and copy the distributed resource model.
You do not need files from a previous tutorial:

<!-- test: headless-setup -->
```bash
mkdir -p generated/tutorial-t5
cp examples/headless/02_resources/net.yaml generated/tutorial-t5/net.yaml
touch generated/tutorial-t5/run.yaml
cat generated/tutorial-t5/net.yaml
```

The model starts with `Ready=2`, `Done=0` and `energy=10`. Work lasts 2 seconds
and consumes 2 energy units/s. The same transition can therefore execute twice,
one instance after the other, consuming 8 units in total.

`net.yaml` defines that behavior. `run.yaml` will select the model and configure
one execution. Open the empty `run.yaml` in your text editor for the next step.
Model and output paths inside a run configuration are relative to that configuration
file. Here, `output_dir: results` resolves to `generated/tutorial-t5/results`.
A relative CLI `--output-dir` is instead resolved from the terminal directory.

## 2. Minimal configuration

Paste this complete configuration into `generated/tutorial-t5/run.yaml` and save:

<!-- test: headless-minimal-config -->
```yaml
model: net.yaml
simulation:
  steps: 10
output:
  save_trace: true
  output_dir: results
analysis:
  save_html_analysis: false
```

Run from the checkout root:

```bash
rapn --config generated/tutorial-t5/run.yaml
```

??? example "See the result"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    Initial: time=0.00, enabled=['Work'], active={}, marking={'Ready': 2, 'Done': 0, 'energy': 10.0, '_resource_error': 0}
    Step 1: time=1.00, enabled=[], active={'Work': [1.0]}, marking={'Ready': 1, 'Done': 0, 'energy': 8.0, '_resource_error': 0}
    Step 2: time=2.00, enabled=['Work'], active={}, marking={'Ready': 1, 'Done': 1, 'energy': 6.0, '_resource_error': 0}
    Step 3: time=3.00, enabled=[], active={'Work': [1.0]}, marking={'Ready': 0, 'Done': 1, 'energy': 4.0, '_resource_error': 0}
    Step 4: time=4.00, enabled=[], active={}, marking={'Ready': 0, 'Done': 2, 'energy': 2.0, '_resource_error': 0}
    Final marking: {'Ready': 0, 'Done': 2, 'energy': 2.0, '_resource_error': 0}
    Trace data saved to: <checkout>/generated/tutorial-t5/results/trace_net
    ```

    Work completes twice. The final marking is `Ready=0, Done=2, energy=2`.
    Each completed execution consumes 4 energy units. The trace is saved in
    `generated/tutorial-t5/results/trace_net/`. This configuration creates no HTML.

The direct command for the same model, step limit and output options is:

```bash
rapn generated/tutorial-t5/net.yaml --steps 10 --save-trace \
  --no-save-html-analysis --output-dir generated/tutorial-t5/results
```

This reruns the model and replaces the same result files. Use `results-direct`
as the output directory if you want to keep both runs.

## 3. Recommended complete configuration

Replace `generated/tutorial-t5/run.yaml` with this complete variant. For this
short teaching run, record every step so the energy changes remain visible.
The later YAML blocks explain individual sections, not separate files.

<!-- test: headless-config -->
```yaml
model: net.yaml

simulation:
  steps: 10

trace:
  trace_detail: full
  step_log_interval: 1
  record_execution_markings: true
  record_blocked_transitions: true
  record_failed_transitions: true
  save_trace_json: false

output:
  trace_mode: latest
  save_trace: true
  output_dir: results

analysis:
  save_html_analysis: false
  full_marking_hover: false

html:
  mode: cdn
  auto_open: false
```

Run it again to replace the compact trace with the detailed one:

```bash
rapn --config generated/tutorial-t5/run.yaml
```

The grouped sections organize options: `simulation` controls how long to run,
`trace` controls recorded detail, `output` selects files/directories, and
`analysis`/`html` control reports. They do not change the model's transitions.

## 4. Simulation section

`steps` is the maximum number of simulator iterations. For example:

```yaml
simulation:
  steps: 10000
```

A step uses the model's `delta_t`, not wall-clock seconds. Our model uses
`delta_t: 1.0`, so the 10-step configuration allows up to 10 simulated seconds.
A model may terminate earlier if its termination logic does so. A larger step
budget cannot create more work after all Ready tokens have been consumed.

## 5. Trace section

A trace is the record of an execution: sampled markings, transition executions
and optional diagnostics. Logging every step of a large system for hours can
produce very large files. Trace settings reduce that recording cost without
changing the simulation's integration step.

| Preset | Step samples | Extra detail |
| --- | --- | --- |
| `full` | Every step by default | Transition start/end markings, blocked and failed-attempt diagnostics |
| `compact` | Every 10 steps by default | No per-execution marking copies or blocked diagnostics. Failed-attempt logging remains enabled |

`step_log_interval: 10` means one sampled state per ten simulation steps, not
one per ten seconds. With `delta_t: 0.1`, that is a one-second sampling interval.
The runner also retains the final state. Transition execution events are not
downsampled by this setting, so the timeline can retain events between marking
samples. A sparse marking plot may miss short-lived intermediate states.

Explicit fields override the preset. To switch the complete configuration to
compact logging, **replace its whole `trace` section** with:

```yaml
trace:
  trace_detail: compact
  step_log_interval: 10
  record_execution_markings: false
  record_blocked_transitions: false
  record_failed_transitions: true
  save_trace_json: false
```

For the plots below, keep the short run's full configuration from section 3.
Changing only `trace_detail` would not remove explicit `step_log_interval` or
recording flags already in the file.

### Why `save_trace_json` is normally false

CSV logs are sufficient for normal trace analysis. Optional `trace.json`
exports the same in-memory log collections in one JSON file, increasing disk
usage. Enable it when a consumer needs it, such as the replay example at the
end of this tutorial. JSON export does not by itself enable full recording.

## 6. Output section

```yaml
output:
  trace_mode: latest
  save_trace: true
  output_dir: results
```

`latest` reuses a stable directory name. `timestamped` preserves separate runs.
For this model, `latest` writes to `generated/tutorial-t5/results/trace_net/`.
The four CSV files answer different questions:

| File | What a row represents | Useful columns |
| --- | --- | --- |
| `step_log.csv` | A sampled simulator state | `step`, `time`, `marking`, `enabled_transitions`, `active_transitions` |
| `transition_execution_log.csv` | An execution instance or a recorded lifecycle/meta-event | `id`, `name`, `event_type`, `start_time`, `end_time`, `status`, `reason`, `initial_marking`, `final_marking` |
| `blocked_transitions_log.csv` | A recorded refusal to start, when this diagnostic is enabled and emitted | `time`, `transition`, `reason`, `marking` |
| `failed_transitions_log.csv` | A logged probabilistic start or completion failure, not every possible abort | `time`, `transition`, `reason`, `random_value`, `fire_probability` (start attempts) |

`marking` is a dictionary-like cell, such as `{'Ready': 0, 'Done': 2, 'energy': 2.0, ...}`.
Completion failures also appear in the execution log with their status/reason.
The failed-log CSV has a fixed schema. Start-specific fields may be empty for
completion failures, so use `reason` and the execution log to interpret them.
Empty diagnostic files do not prove that no refusal or failure occurred.
Some resource-prefilter refusals are not recorded in the blocked log. See
[transition outcomes](../transition-outcomes.md) and [trace options](../tracing.md).

## 7. HTML analysis

Install the visualization extra in the active environment:

```bash
python -m pip install -e '.[viz]'
```

Replace the `analysis` and `html` sections of `run.yaml` with:

```yaml
analysis:
  save_html_analysis: true
  full_marking_hover: false

html:
  mode: cdn
  auto_open: false
```

Then run:

<!-- test: headless-html -->
```bash
rapn --config generated/tutorial-t5/run.yaml
```

Open the generated files on Ubuntu:

```bash
xdg-open generated/tutorial-t5/results/trace_net/combined.html
xdg-open generated/tutorial-t5/results/trace_net/timeline.html
xdg-open generated/tutorial-t5/results/trace_net/marking.html
```

On another desktop, open those paths through your file manager/browser.
`auto_open: false` means the command saves files without opening browser windows.

![Actual resource-run report: two Work executions and the changing token and energy markings](../assets/tutorials/headless-resource-report.png)

*Actual report generated from this tutorial's full, 10-step run. The upper panel
shows Work executing from 0 to 2 s and again from 2 to 4 s. The lower panel shows
Ready decreasing, Done increasing and energy dropping from 10 to 2.*

| HTML mode | How the plot library is supplied | When to use it |
| --- | --- | --- |
| `cdn` | Loads Plotly JavaScript from an external content delivery network (CDN) when the report opens | Smaller HTML files. Internet access is normally required to display plots |
| `embed` | Includes the plot library inside each HTML file | Larger files, but self-contained plot viewing without that network dependency |

To regenerate an offline report without editing YAML:

```bash
rapn --config generated/tutorial-t5/run.yaml --html-mode embed
```

If HTML files are missing, confirm both `save_trace` and `save_html_analysis` are
true. See the [file reference](../reports.md) for all input and output types.

## 8. CLI overrides the YAML config

CLI options override the corresponding YAML fields. For example:

```bash
rapn --config generated/tutorial-t5/run.yaml --steps 50 --step-log-interval 5
```

This changes the iteration limit and marking-sampling interval. It does not
change Work's duration or energy rate. To restore every-step recording for a
short inspection:

```bash
rapn --config generated/tutorial-t5/run.yaml --trace-detail full --step-log-interval 1
```

## 9. Recommended debugging workflow

Start with a short, detailed execution, then explicitly reduce recording for
longer runs:

```bash
rapn --config generated/tutorial-t5/run.yaml --steps 10 --trace-detail full \
  --step-log-interval 1 --output-dir debug

rapn --config generated/tutorial-t5/run.yaml --steps 1000 --trace-detail compact \
  --step-log-interval 10 --no-record-execution-markings \
  --no-record-blocked-transitions --output-dir compact
```

With `--config`, a relative `--output-dir` is resolved beside the configuration
file. Here, `debug` means `generated/tutorial-t5/debug`.
Inspect the short run, where individual state changes remain visible:

```bash
cat generated/tutorial-t5/debug/trace_net/step_log.csv
cat generated/tutorial-t5/debug/trace_net/transition_execution_log.csv
```

For large files, `head -n 6 FILE.csv` shows just the header and first five rows.
The terminal output also prints the marking after each simulation step. A trace
sampling interval changes the saved samples, not the terminal's step-by-step view.

## 10. Working examples

These existing models increase in complexity. Their step limits are short
inspection budgets, not proof that each modeled mission completes.

| Level | Model | What to inspect |
| --- | --- | --- |
| Minimal | One Ready → Work → Done transfer | Input consumption and final output token |
| Simple resource model | Two Work executions sharing an energy budget | Repeated executions, Ready/Done counts and energy |
| Hybrid dynamics | Mass, spring and damper | Numerical position `x` and velocity `v` updates while a task token loops |
| Advanced | Three robots sharing charging infrastructure | Multiple subnetworks, simultaneous activities and resource contention |

<!-- test: headless-working-examples -->
```bash
rapn examples/headless/01_minimal/net.yaml --steps 5 \
  --save-trace --no-save-html-analysis --output-dir generated/tutorial-t5/minimal

rapn examples/headless/02_resources/net.yaml --steps 10 --trace-detail full \
  --save-trace --no-save-html-analysis --output-dir generated/tutorial-t5/resource

rapn src/rapn/templates/03_hybrid_dynamics/01_mass_spring_damper.yaml --steps 100 \
  --save-trace --no-save-html-analysis --output-dir generated/tutorial-t5/mass-spring

rapn src/rapn/templates/05_advanced/03_multi_robot_charging_two_A_one_B/main.yaml \
  --steps 200 --trace-detail compact --save-trace --no-save-html-analysis \
  --output-dir generated/tutorial-t5/three-robots
```

For a short robot/battery example with state printed at every step:

<!-- test: headless-driving -->
```bash
rapn src/rapn/templates/02_features/04_driving_battery.yaml --steps 5 \
  --no-save-trace --no-save-html-analysis
```

Watch `battery` decrease while `drive` is active. This example expresses battery
changes through `action_updates`, whereas the Work example above uses
`resource_rates`. They are different modeling mechanisms, not interchangeable
resource-safety guarantees. [T7](07-battery-cycle.md) explains the complete cycle.

For an optional interactive rover scene, follow [T6](03-pygame-scene.md).
After installing its `pygame` extra, launch the existing scene with:

```bash
rapn-pygame examples/pygame/01_robot_scene/scene.yaml
```

This scene uses its own rover model and bindings. It is not a GUI automatically
inferred from the Work YAML. The [shared-model tutorial T13](11-shared-model.md)
shows how to use one model across headless, Pygame and campaign workflows.

## Use the same tracing workflow for the sample-return mission

The Work net isolates resource consumption. To inspect the rover from T2 with
repeated Drive, Collect and Return actions, generate a fresh copy and run it:

```bash
python examples/mission_lab/prepare.py --output generated/mission-lab-t5
rapn --config generated/mission-lab-t5/run.yaml
xdg-open generated/mission-lab-t5/single-run/trace_mission/combined.html
```

This produces the same CSV/HTML report types as the Work exercise. Look for
Delivered increasing at Return completions. A 100-unit battery cannot meet the
five-sample target. [T13](11-shared-model.md) shows the same model in Pygame and MC.

## 11. Validate long-run trace behavior

This optional maintainer check runs the existing three-robot model for up to
10,000 steps. It records compact state samples every ten steps, measures the
saved trace size and compares it with a 3 MiB budget:

```bash
./scripts/validation/check_trace_size.sh
```

It prints measurements and PASS/FAIL, returning a nonzero exit status if the
budget is exceeded. Its temporary trace directory is removed afterwards unless
an output directory is explicitly supplied. This is a storage regression check,
not a scientific correctness or universal performance proof. See
[Trace and scalability](../tracing.md).

## What to inspect after the run

Return to the report generated in section 7:

```bash
xdg-open generated/tutorial-t5/results/trace_net/combined.html
```

- In `timeline.html`, identify both Work executions and their 2-second durations.
- In `marking.html`, compare Ready, Done and energy. The final values are 0, 2 and 2.
- In `combined.html`, relate the energy decrease to the periods when Work is active.
- Compare the plots with the CSV values. A smooth-looking plot is not evidence
  that unrecorded intermediate states were checked.

## Optional full JSON for animation

This separate short mission has Drive, Collect and Return actions. Record it
with every-step logging and save its JSON alongside the CSV files:

<!-- test: headless-replay-record -->
```bash
rapn examples/headless/03_resource_accounting/mission.yaml --steps 16 \
  --trace-detail full --step-log-interval 1 --save-trace-json --save-trace \
  --no-save-html-analysis --output-dir generated/tutorial-t5/replay
```

Expected: `generated/tutorial-t5/replay/trace_mission/trace.json` contains 17
state samples including time zero. The final state is Delivered=1 and energy=4
at 8 simulated seconds. After installing the optional renderer as described in
[T15](06-trace-animation.md), replay that exact recording:

```bash
rapn-animate examples/headless/03_resource_accounting/mission.yaml \
  --trace generated/tutorial-t5/replay/trace_mission/trace.json \
  --output generated/tutorial-t5/replay/mission.mp4
xdg-open generated/tutorial-t5/replay/mission.mp4
```

This produces a movie from the recording. It does not execute the model again.
Keep compact logging for large experiments that do not need this replay detail.

---

[All tutorials](00-roadmap.md) - [Previous: T4. Define a model](01-model-definition.md) - [Next: T6. Connect a Pygame scene](03-pygame-scene.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
