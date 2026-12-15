# Generated reports and outputs

This page explains what RAPN writes to disk and how to interpret the most
important outputs.

## 1. Headless single-run outputs

A headless run typically creates a trace directory such as:

```text
generated/
└── traces/
    └── trace_2026-08-10_12-00-00/
        ├── step_log.csv
        ├── transition_execution_log.csv
        ├── blocked_transitions_log.csv
        ├── failed_transitions_log.csv
        ├── timeline.html
        ├── marking.html
        └── combined.html
```

### `timeline.html`

Shows **which transitions were active and when**. This is the main report when
you want to inspect execution order, concurrency, and durations.

### `marking.html`

Shows **how place markings evolved over time**. This is the main report when you
want to inspect resources, counters, state variables, or error places.

### `combined.html`

Places both views together:

- **top** — transition timeline;
- **bottom** — marking evolution.

This is usually the most convenient single file to inspect after a headless run.

## 2. Why the trace has multiple files

RAPN separates raw trace data from reports:

- CSV files are the raw machine-readable logs;
- HTML files are human-readable interactive reports built from those CSV files.

The default `compact` trace mode reduces file sizes by sampling the step log and
avoiding redundant per-transition marking copies, while still preserving the
final simulator state.

## 3. Drawing the model itself

A different kind of report is the **Graphviz drawing** of the RAPN model. This
is useful when you want to document the network structure rather than execution.

<div class="image-grid" markdown="1">
  <figure markdown="1">

![Minimal model drawing](assets/minimal_net_initial.svg)

    <figcaption>Example structural drawing of a minimal RAPN model.</figcaption>
  </figure>
  <figure markdown="1">

![Resource model drawing](assets/resources_net_initial.svg)

    <figcaption>Example structural drawing of a resource-aware model.</figcaption>
  </figure>
</div>

See [Graphviz visualization](visualization.md) for commands.

## 4. Monte Carlo outputs

Monte Carlo runs generate summary tables and diagnostic plots. Typical files are:

```text
results/
├── summary.csv
├── summary.json
├── grouped_stats.csv
├── parameter_effects.csv
├── stats.json
└── plots/
    ├── status_counts.png
    ├── final_time_histogram.png
    └── success_rate_by_t1_duration.png
```

### Example plots

<div class="report-grid" markdown="1">
  <figure markdown="1">

![Monte Carlo status counts plot](assets/status_counts.png)

    <figcaption><strong>Status counts.</strong> A compact overview of how often the scenario ended in success, failure, or timeout.</figcaption>
  </figure>
  <figure markdown="1">

![Monte Carlo final time histogram](assets/final_time_histogram.png)

    <figcaption><strong>Final-time histogram.</strong> Useful for understanding the spread of completion times across repeated runs.</figcaption>
  </figure>
  <figure markdown="1">

![Success rate by parameter plot](assets/success_rate_by_t1_duration.png)

    <figcaption><strong>Parameter effect.</strong> Example of a plot showing how one varied parameter affects success rate.</figcaption>
  </figure>
</div>

## 5. Campaign outputs

A campaign is the layer above one Monte Carlo configuration. It typically adds:

- one subdirectory per scenario;
- a scenario-comparison table;
- a top-level summary CSV/JSON.

Use campaigns when you want to answer questions such as:

- Which architecture is more successful?
- How much does one parameter matter across multiple scenarios?
- Which scenario should be investigated further in detail?

## 6. Which report should I open first?

| Your question | Recommended output |
|---|---|
| Which transitions fired and when? | `timeline.html` |
| How did resources or states evolve? | `marking.html` |
| I want both at once | `combined.html` |
| I want a static picture of the model | `rapn-draw` output (`.svg`) |
| I want aggregate stochastic results | Monte Carlo summary + plots |
| I want to compare scenarios | campaign summary |
