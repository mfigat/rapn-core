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

- **top** - transition timeline;
- **bottom** - marking evolution.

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

## Complete outcome accounting

Statistics now include `terminated_runs`, `terminated_rate`, and pointwise
`terminated_ci95_low`/`terminated_ci95_high` intervals under the same assumptions
as the other outcome intervals. They appear in `stats.json`, grouped statistics,
parameter-effect CSV, and campaign summaries. Campaign summaries include counts
for all five outcome categories. Existing fields and per-run CSV/JSON layouts
are preserved; readers should select columns by name and allow additional fields.

| Status | Meaning |
| --- | --- |
| `completed` | A success condition or the compatible default was reached. |
| `failed` | A configured failure condition or `Failed` was reached. |
| `terminated` | Execution stopped normally before the step limit without success or failure. |
| `timeout` | A time or step limit was reached without an accepted success. |
| `deadlock` | Reserved outcome supported by aggregation; the current classifier does not infer it from normal termination. |

A terminated run is not automatically a blocked mission. Interpret its final
marking and reason in the context of the model. Resource integration and model
errors abort execution; they are not counted as stochastic mission failures.
For valid recorded runs, category counts sum to `total_runs` and rates sum to one
(up to rounding). Empty result sets have zero counts and rates; successful-run
statistics and confidence intervals are unavailable rather than fabricated.

`status_counts.png` includes every observed status. The additional
`status_rates_by_<parameter>.png` plots show all five categories as stacked
fractions. Parameter effects pool the other parameters and are descriptive.

The HTML report initially previews 50 records. Load `summary.json` to search,
filter, and sort the full dataset, including reported mission values. The full
table uses pages of 500 rows; use Previous/Next to inspect every matching run.
Serve the result directory with `python -m http.server 8000` if local-file JSON
loading is blocked by the browser. A failed load displays recovery instructions.

Imported or externally constructed results may contain statuses outside these
five categories. `unknown_runs` and `unknown_rate` account for them separately;
their original status remains in the raw records. The HTML report warns when
such records occur and allows filtering by their original names. Do not treat
this accounting bucket as an additional outcome produced by the engine.

## Run the complete graphical reporting walkthroughs

[T10. Generate a Monte Carlo report](tutorials/04-monte-carlo.md#generate-and-explore-the-graphical-monte-carlo-report)
runs 60 trials, generates HTML and PNG plots, and explains full-table loading and
filtering through a local HTTP server.
[T11. Generate a campaign dashboard](tutorials/05-campaigns.md#generate-a-campaign-dashboard-with-scenario-reports)
runs 160 trials across two architecture grids, enables individual scenario
reports, and explains navigation from the overview to each detailed panel.
Both tutorials include screenshots of the actual generated output.
