# Your first RAPN execution

**Prerequisite:** complete [installation](installation.md), activate its environment,
and start in the repository root. This example needs no display or simulator and
normally finishes in a few seconds. Each command below uses that same directory.

## 1. Read the model

`examples/headless/01_minimal/net.yaml` defines two places and one timed transition:

```yaml
delta_t: 1.0
selection_policy: priority
marking:
  Ready: 1
  Done: 0
transitions:
  - name: Work
    duration: 1.0
    input_arcs: {Ready: 1}
    output_arcs: {Done: 1}
```

`Work` takes a token from `Ready`, stays active for one simulated second, and
places a token in `Done` when it completes. `delta_t` is the execution step.

![Ready contains one token, Work executes for one second, and Done receives the token](assets/minimal_overview.svg)

*Circles represent places. The rectangle represents the timed transition. The
arrow direction shows the token flow: Ready → Work → Done.*

## 2. Run and save a trace

<!-- test: command-1 -->
```bash
rapn examples/headless/01_minimal/net.yaml --steps 5 \
  --output-dir generated/first-run --save-trace --no-save-html-analysis
```

A **trace** records how the network's marking changes over simulated time and
which transitions execute. This net has one simple token transfer. Larger nets
can have many concurrent actions, changing resources and failure paths.

RAPN prints the trace directory. `step_log.csv` contains marking samples and
`transition_execution_log.csv` records the transition executions. For this run,
inspect the actual files with:

```bash
cat generated/first-run/trace_net/step_log.csv
cat generated/first-run/trace_net/transition_execution_log.csv
```

A compact trace samples state rather than recording every step. Reusing the same output directory can replace
previous output, so choose a new directory when preserving a run.

## 3. Check the result through Python

<!-- test: command-2 -->
```bash
python - <<'PY'
from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation
sim = build_simulator_from_yaml('examples/headless/01_minimal/net.yaml')
run_simulation(sim, steps=5)
assert sim.marking['Ready'] == 0
assert sim.marking['Done'] == 1
print('Ready=0, Done=1: execution completed')
PY
```

This verifies the final marking, not only that the command exited successfully.

## 4. Generate a project

You can start your own project by copying a built-in model and editing it.
`rapn-init` makes that copy and supplies run/Monte Carlo configurations and model
documentation. It leaves the packaged template unchanged. Use a new target directory:

<!-- test: command-3 -->
```bash
rapn-init --template 01_basics/01_minimal generated/my-first-model
rapn --config generated/my-first-model/run.yaml
```

Read `net.yaml`, `run.yaml` and the generated `MODEL.md` in that directory.
The project also includes a Monte Carlo configuration skeleton that you can edit.
See the [template catalog](templates.md) for all five families and their descriptions.
Good next choices are `01_basics/03_inhibitor` (blocking),
`01_basics/04_resources` (consumption) and `01_basics/05_transition_failure`
(completion failure and recovery).

## 5. Try a small parameter study

A **Monte Carlo study** repeatedly executes a model for specified parameter sets
and summarizes the outcomes. A separate `mc.yaml` selects the RAPN model, values
to vary, repetitions and conditions for success or failure. For example,
`target: marking.energy` changes an initial marking, while
`target: transitions.t1.duration` changes a transition duration.

Here we use the existing `examples/monte_carlo/01_transition_duration/` example.
It is a repeating A → t1 → B/C model, **not** the single Work transition above.
Three initial tokens in A allow three executions. Its configuration varies t1's
duration between 2, 3 and 4 seconds and declares success when B reaches 3.
Inspect both inputs before running:

```bash
cat examples/monte_carlo/01_transition_duration/net.yaml
cat examples/monte_carlo/01_transition_duration/mc.yaml
```

The Monte Carlo runner also supports stochastic durations and outcomes. This
first example varies deterministic durations, so repetitions at the same setting
give the same outcome. A multi-model architecture **campaign** is the next layer,
covered in [T11](tutorials/05-campaigns.md).

<!-- test: command-4 -->
```bash
rapn-mc --config examples/monte_carlo/01_transition_duration/mc.yaml \
  --runs 2 --output-dir generated/first-mc --no-html --no-analysis
```

There are three duration values and two repetitions per value: **six runs**.
Inspect `summary.csv` in the output directory. The run count applies to each
parameter combination, so check the grid size before starting larger studies.
With this example's 100-step horizon, four runs complete and the two longest
duration runs time out. A timeout is a recorded simulation outcome, not a CLI error.

## Which files did you use?

| File | Role |
| --- | --- |
| `net.yaml` | Defines the RAPN model: places, initial marking, transitions and their behavior. |
| `run.yaml` | Selects a model and configures one headless run, logging and reports. |
| `mc.yaml` | Selects a model and configures repeated runs, parameter changes and outcome conditions. |
| `MODEL.md` | Generated model reference for reading. It is not an executable configuration. |
| `step_log.csv`, `transition_execution_log.csv` | Recorded state samples and execution events from one run. |
| `summary.csv` | One result row per Monte Carlo trial, including its parameters and outcome. |

Later, `scene.yaml` connects a RAPN model to a Pygame scene. `campaign.yaml`
groups architecture/scenario studies. Neither file is needed for this first run.
See the [input/output file reference](reports.md#input-files-and-their-commands)
for their commands, syntax guides and optional JSON-to-video replay.

## Next steps

- [Define a resource-aware model](tutorials/01-model-definition.md).
- [Configure traces and optional HTML reports](tutorials/02-headless-config.md).
- [Compare several architectures](tutorials/05-campaigns.md).
- [Check the availability of paper reproduction materials](reproducibility.md).
