# T11. Compare architecture campaigns

**Explore (Intermediate)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Compare the sample-return rover’s speed, charger size and charging threshold under one trial protocol. Interpret scenario reports without confusing fast failure with fast delivery.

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

A **campaign** is the layer above a single Monte Carlo configuration. It runs
multiple RAPN scenarios/architectures under a common evaluation protocol and
writes an aggregate comparison table.

The intended workflow is:

1. RAPN model
2. headless single-run validation
3. Pygame interactive inspection (when useful)
4. Monte Carlo analysis of one scenario
5. rapn-campaign comparison of multiple scenarios/architectures

This structure is directly suited to architecture trade studies such as those in
the accompanying RAPN manuscript, where multiple power, environment,
operational-capability, and rover configurations are evaluated under common
metrics.

## 1. Small campaign example

The repository includes:

```text
examples/campaign/01_architecture_comparison/
├── net.yaml
└── campaign.yaml
```

Validate it without executing simulations:

<!-- test: command-1 -->
```bash
rapn-campaign \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --output-dir generated/tutorial-t11 --dry-run
```

Then run a tiny test:

<!-- test: command-2 -->
```bash
rapn-campaign \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --runs 2 \
  --steps 50 \
  --workers 1 --output-dir generated/tutorial-t11
```

??? example "See the dry-run and small campaign results"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    [Campaign] Summary
    - premium_architecture: runs=8, success=1.000, output=<checkout>/generated/tutorial-t11/premium_architecture
    - simple_architecture: runs=8, success=0.875, output=<checkout>/generated/tutorial-t11/simple_architecture
    Campaign summary: <checkout>/generated/tutorial-t11/campaign_summary.csv
    ```

    The dry-run lists `premium_architecture` and `simple_architecture` with
    resolved model paths. The actual run evaluates four parameter combinations
    per scenario with two repetitions each: **16 runs total**.
    Open `generated/tutorial-t11/index.html` for the campaign overview, or
    `campaign_summary.csv` for two scenario rows with `total_runs=8` each.
    Success/failure are modeled outcomes. Timeout would indicate an insufficient
    step budget. Scenario HTML reports are disabled in this small configuration.

## Sample return with charger policies

Now apply the same campaign mechanism to the rover from T2. Return puts the
rover back at Ready and increments Delivered. The goal is five samples.
Charging is available at base between trips. Generate a fresh project:

```bash
python examples/mission_lab/prepare.py --output generated/mission-lab-t11
rapn-campaign --config generated/mission-lab-t11/campaign.yaml
xdg-open generated/mission-lab-t11/campaign-results/index.html
```

Read `campaign.yaml`: four scenarios combine speeds 1/2 with charging rates 2/8.
Each scenario tests charging thresholds 30/70, with 20 trials per threshold.
That is **160 trials**, not a full research campaign. Travel time is 10/v with
uniform half-width 2/v, travel power is 1+v² and collection takes 5 s at 1 unit/s.
Action completion probability is 0.995. All units and coefficients are illustrative.

??? example "See the charger campaign result"

    Captured summary, with long checkout paths shortened:

    ```text
    [Campaign] Summary
    - speed-1-charger-2: runs=40, success=0.450
    - speed-1-charger-8: runs=40, success=0.450
    - speed-2-charger-2: runs=40, success=0.500
    - speed-2-charger-8: runs=40, success=0.500
    Campaign summary: <checkout>/generated/mission-lab-t11/campaign-results/campaign_summary.csv
    ```

![Actual charger-campaign dashboard](../assets/tutorials/mission-chargers-report.png)

Open a scenario's `report.html` from the dashboard. Group by `charge_threshold`
and compare delivered samples, remaining energy and successful completion time.
A low threshold can send the rover out without enough energy for the round trip.
A stronger charger can reduce waiting time without changing mission success.
Aggregate time includes failed/stalled trials, so filter for successful missions
before interpreting it as delivery speed.

Recharge repeats a one-second positive resource rate while energy is at/below
the threshold. Its guard requires space for the full increment. This is a
simple policy to compare, not an optimal or universally safe controller.
See [T9](07-battery-resource-limits.md) for admission limitations.

## 2. Campaign YAML structure

The YAML below illustrates the schema for your own study. Its `scenarios/`
paths are placeholders and are not files shipped with RAPN. The supplied
runnable file is `examples/campaign/01_architecture_comparison/campaign.yaml`.


```yaml
name: architecture_trade_study
output_dir: results/{campaign_name}

runs: 20
steps: 10000
seed: 42
workers: auto-1

sampling:
  mode: grid

success:
  places:
    mission_success: {eq: 1}

failure:
  places:
    mission_failure: {eq: 1}

report_places:
  - name: energy_used
    target: marking.total_energy_consumed

report:
  html: false
  analysis: true
  plots: false

scenarios:
  - name: architecture_A
    model: scenarios/architecture_A/net.yaml

  - name: architecture_B
    model: scenarios/architecture_B/net.yaml
```

Model paths are resolved relative to `campaign.yaml`.

## 3. Common settings versus scenario overrides

Settings such as `runs`, `steps`, `seed`, `workers`, `sampling`, `success`,
`failure`, `report_places`, and `report` may be declared once at campaign level.

A scenario may override them:

```yaml
scenarios:
  - name: expensive_architecture
    model: scenarios/premium/net.yaml
    runs: 100

  - name: cheap_architecture
    model: scenarios/simple/net.yaml
    runs: 500
```

This is useful when different architecture families require different campaign
sizes while keeping one comparison definition.

## 4. Common and scenario-specific parameters

Common parameter grid:

```yaml
parameters:
  - name: collection_policy
    target: marking.collection_policy
    values: [0, 1]
```

Scenario-specific additions/overrides:

```yaml
scenarios:
  - name: premium
    model: premium/net.yaml
    parameters:
      - name: speed
        target: marking.max_speed
        values: [5, 10, 20]

  - name: simple_team
    model: team/net.yaml
    parameters:
      - name: speed
        target: marking.max_speed
        values: [2.5, 5]
```

When a scenario parameter has the same `name` as a campaign-level parameter,
the scenario definition replaces it. This makes campaign files concise without
silently duplicating a parameter.

## 5. Separate model files versus one parameterized model

Both patterns are useful.

### Separate model files

Use when architectures differ structurally:

```yaml
scenarios:
  - name: one_robot
    model: scenarios/one_robot/main.yaml
  - name: three_robots
    model: scenarios/three_robots/main.yaml
```

### One model with different parameter ranges

Use when the architecture shares one structure but differs in design values:

```yaml
scenarios:
  - name: high_reliability
    model: net.yaml
    parameters:
      - name: reliability
        target: transitions.Execute.completion_probability
        values: [0.98, 1.0]

  - name: low_cost
    model: net.yaml
    parameters:
      - name: reliability
        target: transitions.Execute.completion_probability
        values: [0.85, 0.95]
```

## 6. Outputs

Each scenario receives its own normal Monte Carlo output directory:

```text
results/architecture_trade_study/
├── architecture_A/
│   ├── summary.csv
│   ├── stats.json
│   └── ...
├── architecture_B/
│   ├── summary.csv
│   ├── stats.json
│   └── ...
├── campaign_summary.csv
└── campaign_summary.json
```

`campaign_summary.csv` provides a compact scenario-level comparison including
run count, success/failure/timeout rates, final-time metrics, and output paths.

## 7. Dry-run before an expensive campaign

Always validate paths and expansion first:

```bash
rapn-campaign --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --output-dir generated/tutorial-t11-check --dry-run
```

For a large campaign, then run a cheap smoke version:

```bash
rapn-campaign \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --runs 1 \
  --steps 100 \
  --workers 1 --output-dir generated/tutorial-t11-smoke
```

The smoke run has eight trials in total. Only then substitute the path to your own validated campaign and start its full experiment.

## Generate a campaign dashboard with scenario reports

The quick campaign above disables individual scenario HTML. To explore the
complete reporting module, prepare a copy with **HTML, analysis and plots enabled**.
Run from the checkout root in the active `.venv` terminal:

<!-- test: campaign-report-config -->
```bash
cd "$RAPN_ROOT"
python - <<'CONFIG'
from pathlib import Path
import yaml
source = Path("examples/campaign/01_architecture_comparison/campaign.yaml").resolve()
config = yaml.safe_load(source.read_text())
for scenario in config["scenarios"]:
    scenario["model"] = str((source.parent / scenario["model"]).resolve())
config["report"] = {"html": True, "analysis": True, "plots": True}
output = Path("generated/tutorial-campaign-report.yaml")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(yaml.safe_dump(config, sort_keys=False))
print(f"Report configuration: {output}")
CONFIG
```

The command prints `Report configuration: generated/tutorial-campaign-report.yaml`.
It leaves the supplied example unchanged. Model paths are made absolute because
the copied configuration lives in another directory. To move it to another
computer, regenerate it there or update those paths.

The corresponding report settings are:

```yaml
report:
  html: true
  analysis: true
  plots: true
```

Unlike `rapn-mc`, `rapn-campaign` has no `--html` or `--plots` switches: set these
fields in the campaign YAML. A scenario's own report configuration can override
campaign defaults. Now validate and execute the reporting example:

<!-- test: campaign-graphical-report -->
```bash
rapn-campaign --config generated/tutorial-campaign-report.yaml \
  --output-dir generated/tutorial-campaign-report --dry-run
rapn-campaign --config generated/tutorial-campaign-report.yaml \
  --runs 20 --workers 1 --output-dir generated/tutorial-campaign-report
```

??? example "See actual campaign output (paths shortened)"

    ```text
    [Campaign] Summary
    - premium_architecture: runs=80, success=0.988, output=.../premium_architecture
    - simple_architecture: runs=80, success=0.912, output=.../simple_architecture
    Campaign summary: .../campaign_summary.csv
    ```

    The campaign has **160 runs**: two scenarios, four parameter combinations
    per scenario and 20 repetitions per combination. With seed 42, premium has
    79 completed / 1 failed, and simple has 73 completed / 7 failed. Other outcome
    counts are zero. The terminal rounds rates to three decimal places.

### Open the overview and drill down

```bash
python -m http.server 8017 --bind 127.0.0.1 --directory generated/tutorial-campaign-report
```

Expected: `Serving HTTP on 127.0.0.1 port 8017 ...`. Leave the terminal running
and open [the campaign dashboard](http://127.0.0.1:8017/index.html).
Stop this server with **Ctrl+C** after exploring. Use another port if needed.


![Campaign overview followed by the premium scenario report](../assets/showcase/campaign-report-tour.png){ .rapn-animation data-animation="campaign-report-tour.gif" loading="lazy" decoding="async" width="960" height="600" }


*Animated tour of captured report screenshots: campaign overview → scenario summary → metrics and plots. Open the HTML dashboard to follow its links yourself.*

[Open the full static campaign screenshot](../assets/tutorials/campaign-report.png)

*Actual output from the 160-run example above. This screenshot is a preview of the
HTML dashboard, not a separately drawn chart.*

1. Compare the five outcome categories and termination-time summaries.
2. Search the scenario table for `premium` or `simple`.
3. Follow a scenario's report link. Each opens its own Monte Carlo panel with
   plots, parameter effects, grouped results and individual-run filters.
4. In that panel, load the complete `summary.json` to inspect all 80 runs.
5. Download the campaign CSV/JSON or open `campaign_summary.csv` directly.

![Detailed Monte Carlo panel reached from the premium scenario](../assets/tutorials/campaign-scenario-report.png)

*The premium scenario panel contains 80 runs, including one failed run. Use its
full-run loader and filters as described in T10.*

The output structure is:

```text
generated/tutorial-campaign-report/
├── index.html
├── campaign_summary.csv
├── campaign_summary.json
├── premium_architecture/
│   ├── report.html
│   ├── summary.csv
│   ├── summary.json
│   ├── stats.json
│   └── plots/
└── simple_architecture/
    ├── report.html
    ├── summary.csv
    ├── summary.json
    ├── stats.json
    └── plots/
```

Share the entire directory, not only `index.html`. If a scenario report link is
unavailable, check its effective `report.html` setting and rerun into a new output
directory. The two architecture grids differ in both duration and reliability.
The aggregate comparison does not isolate a causal effect or rank real robots.

## 8. Paper experiments

This tutorial uses a small campaign shipped with RAPN. The full RA-L study
belongs in the locally prepared `rapn-ral-2026` companion: exact scenario models, parameter grids, seeds,
analysis scripts and archived results. Each experiment release should pin a
RAPN version so its results can be reproduced after the engine evolves.

The archive is not included in this release. See [release scope](../reproducibility.md)
and the [article case study](../article-case-study.md) for the S1-S15 / E1-E5 overview.

## Compare outcomes in the campaign overview

Each completed campaign writes `index.html` beside `campaign_summary.csv` and
`campaign_summary.json`. Open it to compare scenario rates and termination times,
search scenario names, download the aggregate data, and follow links to detailed
reports. If HTML generation was disabled for a scenario, the overview marks its
detail report as unavailable. Copy the whole output directory to keep links valid.

The five outcome categories are `completed`, `failed`, `terminated`, `timeout`,
and `deadlock`. The overview includes `terminated` explicitly. Normal termination
without success is not automatically a resource blockage: inspect the run's
reason and final state. JSON and CSV also contain the count for each category.
See [complete outcome accounting](../reports.md#complete-outcome-accounting).

---

[All tutorials](00-roadmap.md) - [Previous: T10. Monte Carlo experiments](04-monte-carlo.md) - [Next: T12. Build a modular model](07-battery-modules.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
