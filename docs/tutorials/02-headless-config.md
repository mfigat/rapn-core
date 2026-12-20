# T5. Run a headless model

**Explore (Intermediate)** | [All 15 tutorials and learning paths](00-roadmap.md)

## Before you start

Open a **terminal** (Bash on Linux/macOS, or WSL on Windows). Use Python 3.10+
and a source checkout of RAPN Core; a wheel alone does not include these repository
examples. Replace the first path if your checkout is elsewhere. Run this block
at the start of each new terminal session:

```bash
cd "$HOME/git/rapn-core"
export RAPN_ROOT="$PWD"
source "$RAPN_ROOT/.venv-review/bin/activate"
python -c "import rapn; print('RAPN environment: ready')"
```

??? info "First visit: create the environment before activating it"

    If `.venv-review/bin/activate` does not exist, run the following from the
    checkout, then repeat the activation block above. Installation needs internet
    access. Use `.venv-review` for execution; a docs-only environment is insufficient.

    ```bash
    python3 -m venv .venv-review
    source .venv-review/bin/activate
    python -m pip install -e '.[dev,viz,pygame]'
    python -m pip check
    ```

    Expected final line: `No broken requirements found.` Installation progress
    and versions vary. See [installation](../installation.md) for platform details.

The activation check prints `RAPN environment: ready`. Unless a step explicitly
changes directories, keep this terminal in **`$RAPN_ROOT`**. Code blocks labelled
YAML are file contents, not terminal commands. Run command blocks in order;
reusing a result directory may replace its files. Choose a new output directory
to preserve an earlier run.

Headless execution is the simplest way to validate a RAPN model, inspect one
execution, generate traces, and automate model checks. In the research workflow
it corresponds to the **RAPN execution** mode used before interactive and
large-scale Monte Carlo evaluation.

## 1. Directory layout

Create an independent exercise directory and copy the distributed minimal model.
You do not need files from a previous terminal session:

```bash
mkdir -p generated/tutorial-t5
cp examples/headless/01_minimal/net.yaml generated/tutorial-t5/net.yaml
```

These commands are silent on success. Your folder now contains `net.yaml`.
Create `generated/tutorial-t5/run.yaml` in your text editor in the next step.
Model paths inside a run configuration are relative to that configuration file.

## 2. Minimal configuration

Paste this complete configuration into `generated/tutorial-t5/run.yaml` and save:

```yaml
model: net.yaml
simulation:
  steps: 100
output:
  save_trace: true
  output_dir: generated/tutorial-t5/results
analysis:
  save_html_analysis: false
```

Run from the checkout root:

```bash
rapn --config generated/tutorial-t5/run.yaml
```

??? example "See the result"

    The `Work` transition completes once. The final marking is `Ready=0, Done=1`.
    The trace is saved in `generated/tutorial-t5/results/trace_net/`.
    Open `step_log.csv` for marking samples and `transition_execution_log.csv`
    for the transition's execution. This configuration deliberately creates no HTML.

The direct command for the same model, step limit and output options is:

```bash
rapn generated/tutorial-t5/net.yaml --steps 100 --save-trace \
  --no-save-html-analysis --output-dir generated/tutorial-t5/results
```

This reruns the model and replaces the same result files. Use `results-direct`
as the output directory if you want to keep both runs.

## 3. Recommended complete configuration

Replace the contents of `generated/tutorial-t5/run.yaml` with this complete variant.
The later YAML blocks explain individual sections, not separate files.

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
  output_dir: generated/tutorial-t5/results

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
  output_dir: generated/tutorial-t5/results
```

`trace_mode` may be:

- `latest` - stable directory name, convenient during development;
- `timestamped` - preserve outputs from multiple runs.

With the output directory above, `latest` creates:

```text
generated/tutorial-t5/results/trace_net/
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
python -m pip install -e ".[viz]"
```

Then enable:

```yaml
analysis:
  save_html_analysis: true

html:
  mode: cdn
  auto_open: false
```

Save those section changes in `generated/tutorial-t5/run.yaml`, then run:

```bash
rapn --config generated/tutorial-t5/run.yaml
```

??? example "See the HTML result"

    Open `generated/tutorial-t5/results/trace_net/combined.html` in your browser.
    It contains the marking plot and execution timeline. `timeline.html` and
    `marking.html` show the individual views. If HTML files are missing, check
    that both `save_trace` and `save_html_analysis` are enabled.

Generated analysis contains timeline, marking, and combined HTML views.
`cdn` keeps HTML substantially smaller; use `embed` when you need a
self-contained offline file.

## 8. CLI overrides the YAML config

You can keep a reusable `run.yaml` and override selected values:

```bash
rapn --config generated/tutorial-t5/run.yaml --steps 500 --step-log-interval 5
```

or temporarily request a full trace:

```bash
rapn --config generated/tutorial-t5/run.yaml --trace-detail full
```

## 9. Recommended debugging workflow

For a newly written model:

```bash
# Short and detailed
rapn --config generated/tutorial-t5/run.yaml --steps 50 --trace-detail full

# Longer and compact
rapn --config generated/tutorial-t5/run.yaml --steps 5000 --trace-detail compact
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

Optional maintainer check: the repository contains a regression test using the
advanced three-robot model. It prints a pass/fail result and trace-size measurements:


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

## Optional full JSON for animation

For a short run, add `--trace-detail full --step-log-interval 1 --save-trace-json --save-trace`.
With `--output-dir generated/mission` and `mission.yaml`, the combined file is
`generated/mission/trace_mission/trace.json`. Follow [trace replay](06-trace-animation.md).
This is optional; keep compact logging for large Monte Carlo campaigns.

---

[All tutorials](00-roadmap.md) | [Previous: T4. Define a model](01-model-definition.md) | [Next: T6. Connect a Pygame scene](03-pygame-scene.md)
