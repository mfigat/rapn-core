# T14. Your own model and study

**Build (Expert)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Move a small rover task model and study outside the source checkout. Keep model inputs, seeds and reports together so the same method scales to the sample-return mission.

This walkthrough reuses `examples/campaign/01_architecture_comparison/`.
It takes a few minutes on a typical laptop and needs only the base package.
Plots are optional. The example is a small architecture comparison, independent
of any paper companion repository.

## 1. Install RAPN Core

Open a Bash terminal (Linux/macOS or WSL) with Python 3.10+ in your checkout,
next to `pyproject.toml`. This tutorial deliberately uses a regular package
installation to verify that the generated project works independently of the
checkout. It uses a separate environment, `.venv-study`, so it does not change
the editable environment used by the other tutorials.

```bash
export RAPN_ROOT="$PWD"
python3 -m venv .venv-study
source "$RAPN_ROOT/.venv-study/bin/activate"
python -m pip install ".[viz]"
python -c "import rapn; print(rapn.__file__)"
```

This regular installation copies the package into the environment. The model
project can live outside the checkout. Keep the environment active after changing
directory. If another checkout is selected by `PYTHONPATH`, remove that setting.
See [installation](../installation.md) for Windows activation and dependencies.

The command above includes the visualization dependencies for section 6.
Expected: the import command prints a path inside `.venv-study/.../site-packages/rapn/`.
In a new terminal, set `RAPN_ROOT` again and activate
`source "$RAPN_ROOT/.venv-study/bin/activate"`, then enter your study directory.
Do not reinstall or regenerate the project just to resume it.

## 2. Generate an independent project

From the core root, choose a **new** sibling directory:

<!-- test: external-create -->
```bash
python scripts/models/create_campaign_project.py ../my-rapn-study
```

The generator refuses existing paths, including symbolic links. It copies the
existing example, not the engine or any private research materials. It produces:

```text
my-rapn-study/
  net.yaml       # model
  run.yaml       # one execution and its trace
  mc.yaml        # repeated execution at one configuration
  campaign.yaml # two architecture alternatives, each with a parameter grid
  MODEL.md       # generated model reference
  README.md      # standalone instructions
  LICENSE
```

```bash
cd ../my-rapn-study
```

All remaining commands run in this new directory. No core source files are
needed during execution. You can later store these files in your own repository.

## 3. Inspect the model and run it once

Open `net.yaml` and `MODEL.md`. One token starts in `Ready`. The `ExecuteMission`
transition takes 2 simulated seconds and finishes in `Done` with probability
0.95, or in `Failed` otherwise. The engine step is 0.1 seconds and the example
sets its engine seed to 42. There are no resource flows in this deliberately
small model. The [battery tutorial](07-battery-cycle.md) demonstrates those.

<!-- test: external-single -->
```bash
rapn-doc net.yaml --output MODEL.md
rapn --config run.yaml
```

Inspect the final state recorded in the CSV trace:

<!-- test: external-state -->
```bash
python - <<'PY'
import ast
import csv
from pathlib import Path
path = Path("generated/single/trace_net/step_log.csv")
with path.open() as stream:
    rows = list(csv.DictReader(stream))
marking = ast.literal_eval(rows[-1]["marking"])
print(marking)
assert marking["Ready"] == 0
assert marking["Done"] == 1 and marking["Failed"] == 0
PY
```

??? example "See the single-run result"

    ```text
    {'Ready': 0, 'Done': 1, 'Failed': 0}
    ```

    The assertion block exits successfully. Open `generated/single/trace_net/`
    for the CSV records and `MODEL.md` for the generated model reference.

The transition event log records completion time. Sampled trace timestamps
include engine observation steps. See [simulation-step semantics](../time-step-sensitivity.md).
A successful single run demonstrates execution, not a probability estimate.

## 4. Run Monte Carlo

<!-- test: external-mc -->
```bash
rapn-mc --config mc.yaml
```

The configuration performs 20 runs at one parameter combination, with master
seed 42 and one worker. Results appear in `generated/mc/`: `summary.csv` and
`summary.json` contain individual outcomes and seeds. `stats.json` contains
aggregate and per-configuration statistics, including interval estimates.

<!-- test: external-mc-results -->
```bash
python - <<'PY'
import pandas as pd
runs = pd.read_csv("generated/mc/summary.csv")
print(runs["status"].value_counts().to_string())
assert len(runs) == 20
assert set(runs["status"]) <= {"completed", "failed"}
PY
```

??? example "See the Monte Carlo result"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    [MC] Summary
    Runs:             20
    Success rate:     1.000
    Failure rate:     0.000
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  2.000000
    P95 final time:   2.000000
    Output dir:       <project>/generated/mc
    Analysis CSV:     <project>/generated/mc/parameter_effects.csv
    HTML report:      <project>/generated/mc/report.html
    ```

    The printed status counts total 20. The configured seed fixes the trials.
    inspect `generated/mc/summary.csv` to see each outcome and its seed.
    The assertion block checks the run count and allowed outcome categories.

The model's 0.95 completion probability is an input. An observed success fraction
is an estimate from this small sample. It need not equal 0.95. Interpret it with
its uncertainty, as explained in [statistics](../mc_statistics.md).

## 5. Compare architecture alternatives

<!-- test: external-campaign -->
```bash
rapn-campaign --config campaign.yaml --output-dir generated/campaign --dry-run
rapn-campaign --config campaign.yaml --output-dir generated/campaign
```

`--dry-run` displays resolved scenario paths without executing simulations.
The campaign evaluates two alternatives. Each has two durations and two
reliability values: four combinations with five runs each, or **40 runs total**.
These are illustrative settings, not measured properties of real robots.

<!-- test: external-comparison -->
```bash
python - <<'PY'
import pandas as pd
table = pd.read_csv("generated/campaign/campaign_summary.csv")
columns = ["scenario", "total_runs", "success_rate", "failure_rate", "mean_final_time"]
print(table[columns].to_string(index=False))
assert set(table["scenario"]) == {"premium_architecture", "simple_architecture"}
assert table["total_runs"].tolist() == [20, 20]
assert (table["timeout_rate"] == 0).all()
PY
```

??? example "See the campaign result"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    [Campaign] Summary
    - premium_architecture: <project>/net.yaml -> <project>/generated/campaign/premium_architecture
    - simple_architecture: <project>/net.yaml -> <project>/generated/campaign/simple_architecture
    ========================================================================
    Campaign scenario: premium_architecture
    Model: <project>/net.yaml
    Output: <project>/generated/campaign/premium_architecture
    ========================================================================
    ========================================================================
    Campaign scenario: simple_architecture
    Model: <project>/net.yaml
    Output: <project>/generated/campaign/simple_architecture
    ========================================================================
    [COMPLETION FAILED] time=2.50, transition=ExecuteMission, r=0.926, completion_prob=0.850

    [Campaign] Summary
    - premium_architecture: runs=20, success=1.000, output=<project>/generated/campaign/premium_architecture
    - simple_architecture: runs=20, success=0.950, output=<project>/generated/campaign/simple_architecture
    Campaign summary: <project>/generated/campaign/campaign_summary.csv
    ```

    The printed table has two rows, `premium_architecture` and
    `simple_architecture`, each with `total_runs=20`. Rates and final times are
    measured outputs from those 40 runs. Open `generated/campaign/index.html`
    for the graphical overview. All assertions should complete without errors.

The premium alternative has shorter modeled durations and higher specified
reliabilities. The summary combines all four configurations within each scenario.
Inspect each scenario's `stats.json` and `summary.csv` to compare equal parameter
settings. `mean_final_time` includes failed runs. It is not the mean successful
completion time. The per-configuration statistics distinguish these populations.
Five repetitions per configuration are an execution check, not strong evidence
that one architecture is superior. Both duration and reliability vary here, so
the comparison does not isolate a single causal factor.

## 6. Visualize and extend

With the optional `viz` dependencies installed:

<!-- test: external-visual -->
```bash
rapn --config run.yaml --output-dir generated/visual \
  --save-html-analysis --html-mode embed
```

Open `generated/visual/trace_net/combined.html` in a browser to inspect the
transition timeline and marking. The embedded report does not need a CDN.

Edit `campaign.yaml` to change the alternatives, stopping limits, seeds or
repetitions. For a larger run, preserve this first result in a separate directory:

```bash
rapn-campaign --config campaign.yaml --runs 200 --output-dir generated/campaign-200
```

That command runs 1,600 simulations: 200 per combination, four combinations
per scenario, two scenarios. Record the package version, configurations and
seeds alongside results. Reusing an output path can replace previous files.
Choose a new path when preserving an experiment.

Model paths in these configurations are resolved relative to their YAML file.
Monte Carlo and campaign output paths are also relative to their configuration.
Single-run output paths and explicit CLI output overrides are relative to the
current working directory. Running from the project directory makes these agree.
For another working directory, pass absolute configuration and output paths.

The same layout can host future research applications. Paper-specific models
and protocols belong in their [separate companion](../research-applications.md).

---

[All tutorials](00-roadmap.md) - [Previous: T13. One model, three workflows](11-shared-model.md) - [Next: T15. Replay recorded executions](06-trace-animation.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
