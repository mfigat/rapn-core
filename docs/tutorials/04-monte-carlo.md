# Tutorial 4 — configure Monte Carlo analysis

Monte Carlo analysis repeatedly executes a RAPN model while varying design,
reliability, resource, timing, or environment parameters. In the RAPN research
workflow, this is the mode used to turn executable architecture models into
quantitative trade-study evidence.

## 1. Directory layout

```text
my_mc/
├── net.yaml
└── mc.yaml
```

## 2. Minimal configuration

```yaml
model: net.yaml
runs: 10
steps: 1000
seed: 42
output_dir: results

success:
  places:
    Done:
      ge: 1

failure:
  places:
    Failed:
      ge: 1
```

Run:

```bash
rapn-mc --config mc.yaml
```

## 3. The three levels of repetition

It helps to distinguish:

1. **one RAPN execution** — one simulator trajectory;
2. **one parameter set** — one sampled/grid combination;
3. **`runs` repetitions** — repeated stochastic executions for that parameter set.

For a grid with 3 speed values and 2 reliability values, `runs: 10` means:

```text
3 × 2 × 10 = 60 RAPN executions
```

## 4. Grid sampling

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

RAPN evaluates the Cartesian product of the `values` lists.

## 5. Parameter targets

The target tells RAPN where to inject the sampled value into a freshly built
simulator.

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

Instead of a Cartesian grid:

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

- `uniform` with `min`, `max`;
- `int_uniform` with `min`, `max`;
- `normal` with `mean`, `sigma` and optional clipping `min`/`max`;
- `choice` with `choices`;
- a fixed `value`.

Use `seed` when reproducibility matters.

## 7. Success and failure criteria

```yaml
success:
  places:
    delivered_samples:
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
rapn-mc --config mc.yaml --workers 4
rapn-mc --config mc.yaml --workers auto
rapn-mc --config mc.yaml --workers auto-1
```

Choose one command. A positive integer sets the process count. `auto` uses the
logical CPU count reported by Python; `auto-N` subtracts N from that count,
with a minimum of one worker. These options parallelize independent runs;
they do not split a single trajectory across CPUs or use a GPU.

The command-line flag takes precedence over YAML. If omitted, the YAML value
is preserved; if neither specifies workers, the default is one. When running
several commands simultaneously, divide the worker counts between them to fit
your CPU and memory resources. The resolved count is saved in
`stats.json` under `runtime_metadata.workers`.

For fixed seeds and inputs, changing the worker count preserves simulation
results; elapsed wall times and progress-display order can differ.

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

Use the [compact rover model from Tutorial 1](01-model-definition.md#13-a-compact-rover-example)
as `net.yaml`. Save the following configuration beside it as `mc.yaml`.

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

## 14. Repository examples

The [battery cycle walkthrough](07-battery-cycle.md) explains the battery model
and plots two deterministic configurations before introducing repeated runs.


```bash
rapn-mc --config examples/monte_carlo/01_transition_duration/mc.yaml
rapn-mc --config examples/monte_carlo/02_navigation_uncertainty/mc.yaml
rapn-mc --config examples/monte_carlo/03_battery_charging/mc.yaml
```

One-command demo:

```bash
./scripts/demo/run_monte_carlo_demo.sh
```

For multiple architectures/scenarios, continue to [Tutorial 5 — campaigns](05-campaigns.md).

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

<div class="nav-buttons" markdown="1">
[Previous: Pygame scene configuration](03-pygame-scene.md){ .rapn-button .secondary }
[Next: multi-scenario campaigns](05-campaigns.md){ .rapn-button }
</div>
