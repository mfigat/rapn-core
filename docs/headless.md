# Headless RAPN execution

`rapn` executes a YAML model without a graphical environment. This is the
recommended mode for model debugging, execution-trace inspection, automated
tests, and scripted experiments.

## Basic run

```bash
rapn examples/headless/01_minimal/net.yaml --steps 20
```

Run from a configuration file:

```bash
rapn --config examples/headless/02_resources/run.yaml
```

## Compact and full tracing

Long robotic simulations can produce very large logs when every marking and
blocked-transition diagnostic is copied at every step. RAPN therefore provides
two presets:

```bash
rapn net.yaml --trace-detail compact
rapn net.yaml --trace-detail full
```

`compact` is the default for direct headless execution:

- step state every 10 steps;
- transition initial/final markings disabled;
- blocked-transition diagnostics disabled;
- failed-transition diagnostics enabled;
- `trace.json` disabled unless explicitly requested.

`full` records every step and full transition execution markings and enables
blocked-transition diagnostics. Use it for short debugging runs.

Override individual settings when needed:

```bash
rapn net.yaml \
  --trace-detail compact \
  --step-log-interval 25 \
  --record-blocked-transitions \
  --record-execution-markings
```

Save the redundant JSON representation only when another tool needs it:

```bash
rapn net.yaml --save-trace-json
```

## Run configuration

Grouped configuration is supported:

```yaml
model: net.yaml

simulation:
  steps: 10000

trace:
  trace_detail: compact
  step_log_interval: 10
  record_execution_markings: false
  record_blocked_transitions: false
  record_failed_transitions: true
  save_trace_json: false

output:
  trace_mode: latest
  save_trace: true
  output_dir: generated

analysis:
  save_html_analysis: true

html:
  mode: cdn
  auto_open: false
```

`cdn` is recommended for routine HTML analysis because it avoids embedding the
Plotly JavaScript bundle into every generated file. Use `embed` only when you
need a fully self-contained offline HTML file.

## Trace outputs

A compact trace directory typically contains:

```text
step_log.csv
transition_execution_log.csv
blocked_transitions_log.csv
failed_transitions_log.csv
```

The final terminated state is forced into `step_log.csv` even when its step
index is not aligned with the sampling interval.

See [Trace and scalability](tracing.md) for the long-run regression test.
