# Monte Carlo analysis

`rapn-mc` repeatedly executes a RAPN model under sampled parameter combinations.
It is the primary mode for quantitative architecture trade studies.

## Small example

```bash
rapn-mc --config examples/monte_carlo/01_transition_duration/mc.yaml
```

Convenience script:

```bash
./scripts/demo/run_monte_carlo_demo.sh
```

## Parallel execution

```bash
rapn-mc --config examples/monte_carlo/01_transition_duration/mc.yaml --workers auto-1
```

`--workers` overrides the YAML setting and accepts a positive integer, `auto`,
or `auto-N`. Without the flag, the existing YAML setting is used (default: one
worker). See the [parallel worker tutorial](tutorials/04-monte-carlo.md#10-parallel-workers)
for resource allocation and reproducibility details.

## Configuration

```yaml
model: net.yaml
runs: 20
steps: 1000
seed: 42
output_dir: results

sampling:
  mode: grid

parameters:
  - name: max_speed
    target: marking.max_speed
    values: [1.0, 2.0, 3.0]

  - name: drive_reliability
    target: transitions.drive.fire_probability
    values: [0.8, 0.95, 1.0]

success:
  places:
    mission_success:
      eq: 1

failure:
  places:
    mission_failure:
      eq: 1

report_places:
  - name: energy_used
    target: marking.total_energy_consumed

report:
  html: true
  analysis: true
  plots: false
```

## Sampling modes

### Grid

`mode: grid` evaluates the Cartesian product of all `values` lists.

### Random

Parameters may also specify supported random distributions and the sampling
configuration may request a fixed number of samples. Always provide `seed` when
results need to be reproducible.

## Parameter targets

Typical injection targets are:

```text
marking.<place_or_variable>
transitions.<transition_name>.duration
transitions.<transition_name>.fire_probability
transitions.<transition_name>.completion_probability
```

Paths must contain nonempty dotted components. Missing intermediate keys or
object attributes fail instead of being created. A final dictionary key may be
new (for example a marking override); check spelling to avoid adding an unused
variable. A parameter without a target remains result metadata only.

## Termination classification

Success and failure conditions use comparisons over final marking values. For
example:

```yaml
success:
  places:
    delivered_samples:
      ge: 10
    mission_time:
      le: 10000
```

Supported comparisons include `gt`, `ge`/`min`, `lt`, `le`/`max`, and `eq`.
Conditions can reference fixed values or values such as `initial.energy` and
`current.energy` where supported by the termination evaluator.


## Trace behavior in Monte Carlo runs

Monte Carlo jobs disable per-run execution tracing by default (`record_trace: false`).
This is important for large campaigns: statistical outputs are collected without keeping
full step/transition histories for every repetition. Enable per-run tracing only for
targeted debugging experiments.

## Outputs

Depending on report settings, the output directory contains:

```text
summary.csv
summary.json
stats.json
grouped_stats.csv
parameter_effects.csv
report.html
plots/
```

The RAPN manuscript uses this mode to compare alternative power architectures,
day/night assumptions, night-operation capability, collection policy, and
single- versus multi-rover configurations. See [Article case study](article-case-study.md).

## Invalid executions and stop criteria

Monte Carlo aborts with an error when `_resource_error` is nonzero, even if
final markings are not saved. Such a run violates the resource integration
contract; it must not enter mission-success or reliability statistics. Inspect
the model and rerun into a new output directory. Any live report from an
interrupted campaign is partial evidence only.

Failure conditions, including the default `Failed` place, take precedence over
success conditions. Dictionary conditions accept only `gt`, `ge`, `min`, `lt`,
`le`, `max`, and `eq`; empty conditions and unknown operators raise an error.
