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

## 2. Run and save a trace

<!-- test: command-1 -->
```bash
rapn examples/headless/01_minimal/net.yaml --steps 5 \
  --output-dir generated/first-run --save-trace --no-save-html-analysis
```

RAPN prints the trace directory. Inspect its `step_log.csv` and
`transition_execution_log.csv`. A compact trace samples state; the transition
log records the execution events. Reusing the same output directory can replace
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

Use a new target directory. `rapn-init` creates model and configuration files:

<!-- test: command-3 -->
```bash
rapn-init --template 01_basics/01_minimal generated/my-first-model
rapn --config generated/my-first-model/run.yaml
```

Read `net.yaml`, `run.yaml` and the generated `MODEL.md` in that directory.
The project also includes a Monte Carlo configuration skeleton that you can edit.

## 5. Try a small parameter study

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

## Next steps

- [Define a resource-aware model](tutorials/01-model-definition.md).
- [Configure traces and optional HTML reports](tutorials/02-headless-config.md).
- [Compare several architectures](tutorials/05-campaigns.md).
- [Check the availability of paper reproduction materials](reproducibility.md).
