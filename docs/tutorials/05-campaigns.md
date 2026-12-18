# Tutorial 5 - define a multi-scenario experiment campaign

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
  --dry-run
```

Then run a tiny test:

<!-- test: command-2 -->
```bash
rapn-campaign \
  --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --runs 2 \
  --steps 50 \
  --workers 1
```

## 2. Campaign YAML structure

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
rapn-campaign --config experiments/group_1/experiment.yaml --dry-run
```

For a large campaign, then run a cheap smoke version:

```bash
rapn-campaign \
  --config experiments/group_1/experiment.yaml \
  --runs 1 \
  --steps 100 \
  --workers 1
```

Only then start the full experiment.

## 8. Paper experiments

This tutorial uses a small campaign shipped with RAPN. The full RA-L study
belongs in the locally prepared `rapn-ral-2026` companion: exact scenario models, parameter grids, seeds,
analysis scripts and archived results. Each experiment release should pin a
RAPN version so its results can be reproduced after the engine evolves.

The archive is not included in this release. See [release scope](../reproducibility.md)
and the [article case study](../article-case-study.md) for the S1–S15 / E1–E5 overview.

<div class="nav-buttons" markdown="1">

[Previous: Monte Carlo configuration](04-monte-carlo.md)

[Then read: generated reports and outputs](../reports.md)

</div>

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
