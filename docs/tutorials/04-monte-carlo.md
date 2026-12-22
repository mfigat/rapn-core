# T10. Monte Carlo experiments

**Explore (Intermediate)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Turn manual rover parameter choices into repeatable grids or random samples. Define outcomes, read actual summaries and inspect partial delivery in the T2 mission.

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

Monte Carlo analysis repeatedly executes a RAPN model while varying design,
reliability, resource, timing, or environment parameters. In the RAPN research
workflow, this is the mode used to turn executable architecture models into
quantitative trade-study evidence.

## 1. Prepare a complete model

Complete [T4, section 13](01-model-definition.md#13-a-compact-rover-example) and
save its rover model as `generated/tutorial-t4/rover.yaml`. Then copy it into
this exercise directory. Stop if the source file is missing:

```bash
mkdir -p generated/tutorial-t10
cp generated/tutorial-t4/rover.yaml generated/tutorial-t10/net.yaml
```

Expected: `generated/tutorial-t10/net.yaml` exists. Do not use T4's minimal model:
it has no `Drive`, `Failed`, `energy` or `max_speed` fields required below.

## 2. Minimal configuration

Create the configuration file, then open it in your text editor:

```bash
touch generated/tutorial-t10/mc.yaml
```

Save the following YAML in it. This file configures the experiment, while
`net.yaml` contains the RAPN model being tested:

```yaml
model: net.yaml
runs: 10
steps: 1000
seed: 42
workers: 1
output_dir: results-minimal
success:
  places:
    Done: {ge: 1}
failure:
  places:
    Failed: {ge: 1}
```

`success` and `failure` define how to interpret the marking of a trial.
`Done: {ge: 1}` means success when Done contains at least one token.
`Failed: {ge: 1}` means failure when Failed contains at least one token. `ge`
stands for “greater than or equal to”. These are your mission criteria, not
conditions for a transition to start. They do not create or modify places.
If both are true, failure takes precedence. If neither is met, stopping the model
is not automatically success. A run that exhausts its step budget is a timeout.
See [outcome classification](../monte-carlo.md).

| Field | Role in this experiment |
| --- | --- |
| `model` | Relative path to the model YAML, resolved from this configuration. |
| `runs` | Number of fresh executions per parameter set. |
| `steps` | Maximum simulation iterations per execution. |
| `seed` | Reproducible job-seed generation for the study. |
| `workers` | Number of worker processes. Start with one while inspecting results. |
| `output_dir` | Destination for summaries, relative to this configuration. |
| `success`, `failure` | Predicates that classify the mission outcome. |

The [file reference](../reports.md#input-files-and-their-commands) distinguishes
model, run, scene, Monte Carlo and campaign inputs. Manim replay consumes the
model plus a trace, rather than a separate MC or scene configuration.

Run from the repository root:

```bash
rapn-mc --config generated/tutorial-t10/mc.yaml
```

??? example "See the result"

    Actual captured summary (progress redraws and wall-clock measurements omitted).
    Paths are shown relative to your checkout:

    ```text
    [MC] Summary
    Runs:             10
    Success rate:     1.000
    Failure rate:     0.000
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  5.000000
    P95 final time:   5.000000
    Output dir:       <checkout>/generated/tutorial-t10/results-minimal
    Analysis CSV:     <checkout>/generated/tutorial-t10/results-minimal/parameter_effects.csv
    HTML report:      <checkout>/generated/tutorial-t10/results-minimal/report.html
    ```

    The runner completes 10 trials and saves `summary.csv`, `summary.json` and
    `stats.json` under `generated/tutorial-t10/results-minimal/`.
    Read the `status` column: each trial is `completed` or `failed`, because the
    rover's completion probability is 0.99. Failures are modeled outcomes.
    The ten trials are not ten different parameter combinations.

Sections 3-12 explain configuration fragments. Apply only the fields you need.
Section 13 provides a separate complete configuration ready to run.

## 3. The three levels of repetition

It helps to distinguish:

1. **one RAPN execution** - one simulator trajectory.
2. **one parameter set** - one sampled/grid combination.
3. **`runs` repetitions** - repeated stochastic executions for that parameter set.

For a grid with 3 speed values and 2 reliability values, `runs: 10` means:

```text
3 × 2 × 10 = 60 RAPN executions
```

## 4. Grid sampling

Open `generated/tutorial-t10/mc.yaml` from section 2. Add the following two
**top-level** sections after `failure`, at the same indentation as `model`.
If `sampling` or `parameters` already exists, replace it rather than adding a
second copy. Keep the model, seed, output and outcome fields.

```yaml
sampling:
  mode: grid

parameters:
  - name: max_speed
    target: marking.max_speed
    values: [1.0, 2.0, 3.0]

  - name: drive_reliability
    target: transitions.Drive.completion_probability
    values: [0.8, 0.95, 1.0]
```

RAPN evaluates every pair in the Cartesian product: 3 speeds × 3 reliabilities
× 10 repetitions = 90 executions. Run the edited file again:

```bash
rapn-mc --config generated/tutorial-t10/mc.yaml
```

The summary now starts with `Runs: 90`. Its exact success rate depends on the
sampled action outcomes. Reusing `results-minimal` replaces that earlier report.
Choose another `output_dir` in the YAML to preserve it.

??? example "See the 90-trial grid summary"

    Captured output (wall time omitted, output directory normalized to the tutorial):

    ```text
    [MC] Summary
    Runs:             90
    Success rate:     0.911
    Failure rate:     0.089
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  5.000000
    P95 final time:   5.000000
    Output dir:       <checkout>/generated/tutorial-t10/results-minimal
    Analysis CSV:     <checkout>/generated/tutorial-t10/results-minimal/parameter_effects.csv
    HTML report:      <checkout>/generated/tutorial-t10/results-minimal/report.html
    ```

## 5. Parameter targets

The target tells RAPN where to inject the sampled value into a freshly built
simulator. `marking.energy_max` changes a numeric place, while
`transitions.Drive.duration` changes an action parameter. Together these targets
define the design space to explore, not additional places or transitions.

Changing a capacity variable alone does not necessarily change a resource limit
already resolved when the model was loaded. Check the model's parameter binding.
In this rover, `max_speed` controls the position update, not Drive's fixed duration.
For a fixed-distance experiment, derive duration and power together as in T2/T11.

Common examples:

```text
marking.energy_max
marking.max_speed
transitions.Drive.duration
transitions.Drive.fire_probability
transitions.Drive.completion_probability
transitions.Drive.priority
```

Because the injection mechanism follows dotted object paths, other writable
simulator/transition attributes can also be targeted when appropriate. For a
public experiment, prefer stable, documented targets such as marking values and
transition parameters.

## 6. Random sampling

To sample a larger space without enumerating every grid point, replace the
`sampling` and `parameters` sections of the same `mc.yaml` with the following.
Keep its remaining fields. This selects 100 parameter sets, each repeated `runs`
times (1,000 trials with the section-2 setting).

```yaml
sampling:
  mode: random
  samples: 100

parameters:
  - name: speed
    target: marking.max_speed
    distribution: uniform
    min: 1.0
    max: 5.0

  - name: reliability
    target: transitions.Drive.completion_probability
    distribution: choice
    choices: [0.9, 0.95, 0.99]
```

Supported random specifications currently include:

- `uniform` with `min`, `max`.
- `int_uniform` with `min`, `max`.
- `normal` with `mean`, `sigma` and optional clipping `min`/`max`.
- `choice` with `choices`.
- a fixed `value`.

`uniform` draws a real value over the stated interval. `int_uniform` draws an
integer with both endpoints included. `normal` draws around `mean` with standard
deviation `sigma` and applies any configured clipping bounds. `choice` randomly
selects a listed item, with replacement across parameter sets. A fixed `value`
does not vary.

In grid mode, `values: [0.9, 0.95, 0.99]` visits all three choices. In random mode,
`distribution: choice` with `choices` draws one item per sampled set. It may
repeat some values and omit others. These are different experimental designs.

Use `seed` for repeatability, then execute the edited file:

```bash
rapn-mc --config generated/tutorial-t10/mc.yaml
```

Expect `Runs: 1000` with the settings above. Section 13 supplies a complete
replacement configuration when you want to return to a small grid.

??? example "See the 1,000-trial random study summary"

    Captured output (wall time omitted, output directory normalized to the tutorial):

    ```text
    [MC] Summary
    Runs:             1000
    Success rate:     0.942
    Failure rate:     0.058
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  5.000000
    P95 final time:   5.000000
    Output dir:       <checkout>/generated/tutorial-t10/results-minimal
    Analysis CSV:     <checkout>/generated/tutorial-t10/results-minimal/parameter_effects.csv
    HTML report:      <checkout>/generated/tutorial-t10/results-minimal/report.html
    ```

## 7. Success and failure criteria

The next fragment illustrates a larger sample-return mission. It is not a patch
for the small rover, which uses `Done`/`Failed`. All conditions listed inside
one `places` mapping must hold together (logical AND): ten delivered samples
**and** an energy reserve of at least ten units. Multiple failure conditions
also mean AND, not “any of these failures”. Define a model-level failure flag
when you need several alternative causes to trigger one outcome.

```yaml
success:
  places:
    delivered_samples:
      ge: 10
    energy:
      ge: 10

failure:
  places:
    mission_failure:
      eq: 1
```

Supported comparisons:

```text
gt
ge / min
lt
le / max
eq
```

Failure is checked before success if both become true.

Conditions may refer to the initial/current marking in a comparison value:

```yaml
failure:
  places:
    energy:
      lt: initial.energy
```

## 8. Step and time limits

```yaml
steps: 100000
max_time: 10000
```

The simulator stops according to its execution, while classification also uses
the configured step/time limits. Do not treat reaching a step limit as success
unless that is explicitly meaningful for the experiment.

## 9. Report selected marking values

```yaml
report_places:
  - name: energy_used
    target: marking.total_energy_consumed

  - name: samples_delivered
    target: marking.samples_delivered
```

These become columns in the Monte Carlo outputs without saving the full final
marking for every run.

## 10. Parallel workers

Independent Monte Carlo runs can execute in separate CPU processes. Override
the YAML worker setting for a command without editing the configuration:

```bash
rapn-mc --config generated/tutorial-t10/mc.yaml --workers 4
rapn-mc --config generated/tutorial-t10/mc.yaml --workers auto
rapn-mc --config generated/tutorial-t10/mc.yaml --workers auto-1
```

Choose one command. A positive integer sets the process count. `auto` uses the
logical CPU count reported by Python. `auto-N` subtracts N from that count,
with a minimum of one worker. These options parallelize independent runs.
They do not split a single trajectory across CPUs or use a GPU.

The command-line flag takes precedence over YAML. If omitted, the YAML value
is preserved. If neither specifies workers, the default is one. When running
several commands simultaneously, divide the worker counts between them to fit
your CPU and memory resources. The resolved count is saved in
`stats.json` under `runtime_metadata.workers`.

For fixed seeds and inputs, changing the worker count preserves simulation
results. Elapsed wall times and progress-display order can differ.

The equivalent persistent YAML settings are:

```yaml
workers: 4
```

or:

```yaml
workers: auto
```

or reserve one CPU:

```yaml
workers: auto-1
```

For debugging and deterministic inspection of console output, start with
`workers: 1`.

## 11. Reporting

```yaml
report:
  html: true
  analysis: true
  plots: false
```

Typical outputs include:

```text
summary.csv
summary.json
stats.json
grouped_stats.csv
parameter_effects.csv
report.html
```

## 12. Why per-run traces are disabled by default

A large Monte Carlo campaign may contain thousands of executions. Keeping the
full trace from every run would overwhelm both memory and storage. The MC runner
therefore uses:

```yaml
record_trace: false
```

by default. Use headless mode with detailed tracing to diagnose individual
executions, then use MC mode for aggregated statistics.

## 13. Complete small example

Use the [T4. Define a model](01-model-definition.md#13-a-compact-rover-example)
already copied as `generated/tutorial-t10/net.yaml`. Replace the entire contents
of `generated/tutorial-t10/mc.yaml` with the configuration below.

<!-- test: mc-config -->
```yaml
model: net.yaml
runs: 20
steps: 1000
seed: 42
workers: 1
output_dir: results

sampling:
  mode: grid

parameters:
  - name: speed
    target: marking.max_speed
    values: [1.0, 2.0, 3.0]

  - name: reliability
    target: transitions.Drive.completion_probability
    values: [0.90, 0.99]

success:
  places:
    Done: {ge: 1}

failure:
  places:
    Failed: {ge: 1}

report_places:
  - name: final_energy
    target: marking.energy

report:
  html: true
  analysis: true
  plots: false
```

Run the full grid, then inspect its output (MC output paths are relative to `mc.yaml`):

```bash
rapn-mc --config generated/tutorial-t10/mc.yaml
python - <<'RESULTS'
import csv
from pathlib import Path
rows = list(csv.DictReader(Path("generated/tutorial-t10/results/summary.csv").open()))
print(f"Total runs: {len(rows)}")
for status in sorted({row["status"] for row in rows}):
    print(f"{status}: {sum(row['status'] == status for row in rows)}")
RESULTS
```

??? example "See the grid result"

    Actual captured summary (progress redraws and wall-clock measurements omitted).
    Paths are shown relative to your checkout:

    ```text
    [MC] Summary
    Runs:             120
    Success rate:     0.958
    Failure rate:     0.042
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  5.000000
    P95 final time:   5.000000
    Output dir:       <checkout>/generated/tutorial-t10/results
    Analysis CSV:     <checkout>/generated/tutorial-t10/results/parameter_effects.csv
    HTML report:      <checkout>/generated/tutorial-t10/results/report.html
    ```

    ```text
    Total runs: 120
    completed: 115
    failed: 5
    ```

    The final inspection prints `Total runs: 120`: three speeds, two reliabilities
    and 20 repetitions per combination. The status counts must sum to 120.
    `results/report.html` opens the report. `results/stats.json` includes
    per-configuration estimates. These paths are inside `generated/tutorial-t10/`.
    For this model every trial ends with 45 energy units. Only speed and
    completion reliability vary. Timing is fixed, so speed changes the distance
    update, not the action duration.

## 14. Repository examples

The [battery cycle walkthrough](07-battery-cycle.md) explains the battery model
and plots two deterministic configurations before introducing repeated runs.


```bash
rapn-mc --config examples/monte_carlo/01_transition_duration/mc.yaml \
  --output-dir generated/tutorial-t10/01_transition_duration
rapn-mc --config examples/monte_carlo/02_navigation_uncertainty/mc.yaml \
  --output-dir generated/tutorial-t10/02_navigation_uncertainty
rapn-mc --config examples/monte_carlo/03_battery_charging/mc.yaml \
  --output-dir generated/tutorial-t10/03_battery_charging
```

??? example "See 01_transition_duration results"

    ```text
    [MC] Summary
    Runs:             30
    Success rate:     0.667
    Failure rate:     0.000
    Timeout rate:     0.333
    Deadlock rate:    0.000
    Mean final time:  8.333333
    P95 final time:   10.000000
    Output dir:       <checkout>/generated/tutorial-t10/01_transition_duration
    Analysis CSV:     <checkout>/generated/tutorial-t10/01_transition_duration/parameter_effects.csv
    HTML report:      <checkout>/generated/tutorial-t10/01_transition_duration/report.html
    ```

??? example "See 02_navigation_uncertainty results"

    ```text
    [MC] Summary
    Runs:             45
    Success rate:     1.000
    Failure rate:     0.000
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  6.635556
    P95 final time:   11.540000
    Output dir:       <checkout>/generated/tutorial-t10/02_navigation_uncertainty
    Analysis CSV:     <checkout>/generated/tutorial-t10/02_navigation_uncertainty/parameter_effects.csv
    HTML report:      <checkout>/generated/tutorial-t10/02_navigation_uncertainty/report.html
    ```

??? example "See 03_battery_charging results"

    ```text
    [MC] Summary
    Runs:             45
    Success rate:     1.000
    Failure rate:     0.000
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  18.644444
    P95 final time:   29.200000
    Output dir:       <checkout>/generated/tutorial-t10/03_battery_charging
    Analysis CSV:     <checkout>/generated/tutorial-t10/03_battery_charging/parameter_effects.csv
    HTML report:      <checkout>/generated/tutorial-t10/03_battery_charging/report.html
    ```

One-command demo:

```bash
./scripts/demo/run_monte_carlo_demo.sh
```

For multiple architectures/scenarios, continue to [T11. Compare architecture campaigns](05-campaigns.md).

## Generate and explore the graphical Monte Carlo report

This standalone example uses a distributed configuration. It does not depend on
the hand-written rover above. In the activated terminal, return to the checkout
root and run:

<!-- test: mc-graphical-report -->
```bash
cd "$RAPN_ROOT"
rapn-mc --config examples/monte_carlo/01_transition_duration/mc.yaml \
  --runs 20 --seed 123 --workers 1 --html --plots \
  --output-dir generated/tutorial-mc-report
```

`--html` builds the panel, `--plots` saves its PNG plots, and the configuration
keeps analysis enabled. `--no-analysis` would disable both reports and plots.
The three duration values each receive 20 runs: **60 runs total**. This model
varies a fixed duration. Repeated outcomes within one setting are deterministic.

??? example "See actual console output (excerpt)"

    ```text
    [MC] Summary
    Runs:             60
    Success rate:     0.667
    Failure rate:     0.000
    Timeout rate:     0.333
    Deadlock rate:    0.000
    Mean final time:  8.333333
    P95 final time:   10.000000
    ```

    The final lines give paths to `parameter_effects.csv` and `report.html`.
    Machine paths and wall times vary. The 20 timeouts at duration 4 are expected:
    the 100-step budget is too short to produce the required three tokens.

### Open the panel with all its interactive features

Start a local HTTP server in the **same activated terminal**:

```bash
python -m http.server 8016 --bind 127.0.0.1 --directory generated/tutorial-mc-report
```

Expected: `Serving HTTP on 127.0.0.1 port 8016 ...`. Leave this terminal running
and open [the Monte Carlo panel](http://127.0.0.1:8016/report.html) in your browser.
Stop the server with **Ctrl+C** when finished. If port 8016 is busy, choose another
port and change the browser URL to match.


![Tour of the 60-run report: summary, outcomes and duration effects](../assets/showcase/mc-report-tour.png){ .rapn-animation data-animation="mc-report-tour.gif" loading="lazy" decoding="async" width="960" height="600" }


[Open the full static screenshot](../assets/tutorials/mc-report.png)

*Screenshot tour of an actual generated report: 40 completed runs and 20 timeouts.
The GIF cycles through captured report sections. Open the local HTML panel to interact with the data.*

1. Read **Summary** and **Computational cost**. Distinguish model time from wall time.
2. Inspect **Plots**, **Parameter effects** and **Grouped results**. Compare duration
   2, 3 and 4. Do not interpret the aggregate success rate as a single design's reliability.
3. Scroll to **Runs preview** and click **Load full runs from summary.json**.
   The initial preview contains only 50 rows. The full dataset has 60.
4. Select `timeout`, search for a parameter or seed, and sort the table headers.
   The timeout filter should return 20 runs.
5. Open **Configuration** and **Model (RAPN YAML)** to check the inputs.

Opening the HTML as a file works for static content, but browser restrictions can
block loading `summary.json`. The localhost server above enables the full table.
Keep `report.html`, CSV/JSON files and `plots/` together when sharing the results.
See [T11](05-campaigns.md#generate-a-campaign-dashboard-with-scenario-reports)
for the campaign overview and links to individual scenario panels.

## From the mission lab to an automatic study

T2 lets you choose battery and travel settings by hand. Here you can enumerate
those choices and retain all trial outcomes. Generate the same repeated
Drive–Collect–Return teaching model, then run its energy grid:

```bash
python examples/mission_lab/prepare.py --output generated/mission-lab-t10
rapn-mc --config generated/mission-lab-t10/mc.yaml
xdg-open generated/mission-lab-t10/mc-results/report.html
```

The YAML varies initial energy 50/100 for a five-sample goal, with 20 repetitions
per setting and independently sampled travel durations. It produces 40 rows.
Inspect delivered samples as well as success: a rover can bring back some
samples without reaching all five. Capacity remains 100.

The [T11 charger campaign](05-campaigns.md#sample-return-with-charger-policies)
adds speed, charger rate and the charging threshold. The [T13 workflow](11-shared-model.md)
opens this same model in Pygame before studying it in batches.

## Typical outputs

Monte Carlo execution usually produces summary tables and plots. Examples are
shown on [Generated reports and outputs](../reports.md).

<div class="report-grid" markdown="1">
<figure markdown="1">

![Status counts plot](../assets/status_counts.png)

<figcaption>Status counts from a generated Monte Carlo report.</figcaption>
</figure>
<figure markdown="1">

![Success rate by duration plot](../assets/success_rate_by_t1_duration.png)

<figcaption>Example parameter-effect plot from a generated Monte Carlo report.</figcaption>
</figure>
</div>

---

[All tutorials](00-roadmap.md) - [Previous: T9. Resource limits and admission](07-battery-resource-limits.md) - [Next: T11. Compare architecture campaigns](05-campaigns.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
