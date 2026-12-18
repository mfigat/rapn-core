# Tutorial 2 - configure a headless RAPN run

Headless execution is the simplest way to validate a RAPN model, inspect one
execution, generate traces, and automate model checks. In the research workflow
it corresponds to the **RAPN execution** mode used before interactive and
large-scale Monte Carlo evaluation.

## 1. Directory layout

Start with:

```text
my_run/
├── net.yaml
└── run.yaml
```

`run.yaml` references the network model using a path relative to the run config.

## 2. Minimal configuration

```yaml
model: net.yaml

simulation:
  steps: 100
```

Run:

```bash
rapn --config run.yaml
```

The equivalent direct CLI command is:

```bash
rapn net.yaml --steps 100
```

## 3. Recommended complete configuration

<!-- test: headless-config -->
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
  save_html_analysis: false
  full_marking_hover: false

html:
  mode: cdn
  auto_open: false
```

The loader accepts grouped sections to keep configuration readable. Internally,
fields from `simulation`, `trace`, `output`, and `analysis` are flattened into
the run options.

## 4. Simulation section

```yaml
simulation:
  steps: 10000
```

`steps` is the maximum number of simulator iterations. A model may terminate
earlier if its own termination logic does so.

## 5. Trace section

For routine/long runs use:

```yaml
trace:
  trace_detail: compact
```

Compact mode defaults to:

```text
step_log_interval            10
record_execution_markings    false
record_blocked_transitions   false
record_failed_transitions    true
```

For short debugging runs:

```yaml
trace:
  trace_detail: full
```

Full mode records every step, transition start/end markings, and blocked
transition diagnostics. This is deliberately more expensive.

Individual fields override the preset:

```yaml
trace:
  trace_detail: compact
  step_log_interval: 25
  record_failed_transitions: true
```

### Why `save_trace_json` is normally false

The CSV files already hold the trace information needed by the analysis tools.
`trace.json` duplicates the in-memory trace and can become large in long
multi-robot executions. Enable it only if another workflow specifically needs
JSON:

```yaml
trace:
  save_trace_json: true
```

## 6. Output section

```yaml
output:
  trace_mode: latest
  save_trace: true
  output_dir: generated
```

`trace_mode` may be:

- `latest` - stable directory name, convenient during development;
- `timestamped` - preserve outputs from multiple runs.

For `net.yaml`, `latest` typically creates:

```text
generated/trace_net/
```

with:

```text
step_log.csv
transition_execution_log.csv
blocked_transitions_log.csv
failed_transitions_log.csv
```

## 7. HTML analysis

Install visualization dependencies:

```bash
pip install -e ".[viz]"
```

Then enable:

```yaml
analysis:
  save_html_analysis: true

html:
  mode: cdn
  auto_open: false
```

Generated analysis may contain timeline, marking, and combined HTML views.
`cdn` keeps HTML substantially smaller; use `embed` when you need a
self-contained offline file.

## 8. CLI overrides the YAML config

You can keep a reusable `run.yaml` and override selected values:

```bash
rapn --config run.yaml --steps 500 --step-log-interval 5
```

or temporarily request a full trace:

```bash
rapn --config run.yaml --trace-detail full
```

## 9. Recommended debugging workflow

For a newly written model:

```bash
# Short and detailed
rapn --config run.yaml --steps 50 --trace-detail full

# Longer and compact
rapn --config run.yaml --steps 5000 --trace-detail compact
```

Then inspect the generated CSV files and, if useful, enable HTML analysis.

## 10. Working examples

Minimal:

```bash
rapn --config examples/headless/01_minimal/run.yaml
```

Resource-aware:

```bash
rapn --config examples/headless/02_resources/run.yaml
```

Convenience script:

```bash
./scripts/demo/run_headless_demo.sh
```

## 11. Validate long-run trace behavior

The repository contains a regression test using the advanced three-robot model:

```bash
./scripts/validation/check_trace_size.sh
```

It checks that a long compact execution remains within a defined output-size
budget. See [Trace and scalability](../tracing.md).

## What to inspect after the run

If visualization dependencies are installed and `save_html_analysis: true` is
enabled, open the generated HTML outputs (the minimal configuration only saves CSV traces):

- `timeline.html` - transition execution over time;
- `marking.html` - marking evolution over time;
- `combined.html` - both in a single view.

See [Generated reports and outputs](../reports.md) for a guided explanation.

<div class="nav-buttons" markdown="1">

[Previous: define a RAPN model](01-model-definition.md)

[Next: connect RAPN to Pygame](03-pygame-scene.md)

</div>

## Optional full JSON for animation

For a short run, add `--trace-detail full --step-log-interval 1 --save-trace-json --save-trace`.
With `--output-dir generated/mission` and `mission.yaml`, the combined file is
`generated/mission/trace_mission/trace.json`. Follow [trace replay](06-trace-animation.md).
This is optional; keep compact logging for large Monte Carlo campaigns.
