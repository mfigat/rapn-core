# Independent architecture-comparison project

This generic RAPN Core example models one timed mission action with stochastic
success or failure. It is not a reproduction of a research paper. Install
RAPN Core (`python -m pip install .` from its source checkout) and keep that
environment active. The Python import and command names remain `rapn`.

From the core checkout, create an independent copy:

```bash
python scripts/models/create_campaign_project.py ../my-rapn-study
cd ../my-rapn-study
```

If this directory was already generated, start below. All following commands
run from the directory containing `net.yaml`; the core checkout is not needed.

## 1. Read the model

```bash
rapn-doc net.yaml --output MODEL.md
```

Open `MODEL.md` and `net.yaml`. `ExecuteMission` consumes `Ready`, takes 2
simulated seconds and produces `Done` with probability 0.95, or `Failed`
otherwise. The seed is 42 and the execution step is 0.1 seconds.

## 2. Execute once

```bash
rapn --config run.yaml
```

Inspect `generated/single/trace_net/step_log.csv` and
`transition_execution_log.csv`. The supplied seed finishes with `Done=1`,
`Ready=0`, `Failed=0`. A single run does not estimate reliability.

## 3. Run Monte Carlo

```bash
rapn-mc --config mc.yaml
```

This runs 20 repetitions at one configuration. Inspect `generated/mc/summary.csv`
for individual outcomes, and `stats.json` for statistics and intervals.

## 4. Run the campaign

```bash
rapn-campaign --config campaign.yaml --output-dir generated/campaign --dry-run
rapn-campaign --config campaign.yaml --output-dir generated/campaign
```

Two scenarios each combine two durations and two reliability values, with five
runs per combination: 40 runs in total. These are illustrative parameters.

## 5. Compare results

```bash
python - <<'PY'
import pandas as pd
table = pd.read_csv("generated/campaign/campaign_summary.csv")
print(table[["scenario", "total_runs", "success_rate", "mean_final_time"]].to_string(index=False))
PY
```

The summary pools four parameter combinations per scenario. Inspect each
scenario's `stats.json` for per-configuration outcomes and intervals.
`mean_final_time` includes failures. Five runs per combination only check the
workflow; they do not establish a precise success rate or a reliable ranking.
The premium scenario specifies shorter durations and higher reliabilities.

## 6. Optional plots and further experiments

If the `viz` extra is installed, run:

```bash
rapn --config run.yaml --output-dir generated/visual \
  --save-html-analysis --html-mode embed
```

Open `generated/visual/trace_net/combined.html`. To change the comparison, edit
`campaign.yaml` and run into a new output directory. Model paths are relative to
their config file; run these commands from this project directory to keep all
outputs here. Reusing output paths can overwrite earlier results.

Keep the model files, parameters, seeds and installed `rapn-core` version with
each experiment. This project needs no ROS, external simulator or private repository.
