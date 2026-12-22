# T3. Compare architectures

**Introduction (Beginner)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Compare repeated sample-return trials across power assumptions. Distinguish partial delivery, full mission success and statistical uncertainty.

A seven-step guide to architecture comparisons and uncertainty.
No installation is needed for the interactive guide. JavaScript replays results
computed by RAPN Core. It does not simulate a second implementation of RAPN.

[Open the lab in a full browser tab](../assets/interactive/index.html?lesson=architectures){ .md-button }

<iframe src="../../assets/interactive/index.html?lesson=architectures" title="Which architecture should you choose?" style="width:100%;height:1250px;border:1px solid #8a9c9c;border-radius:12px" loading="lazy"></iframe>

## Run the same inputs locally

Open a **Bash terminal**. If RAPN is not installed yet, complete the
[first-time environment setup in T2](09-interactive-mission.md#1-activate-rapn-from-its-repository).
Open a terminal in your checkout, next to `pyproject.toml`, then activate it
and unpack a fresh bundle:

```bash
export RAPN_ROOT="$PWD"
source "$RAPN_ROOT/.venv/bin/activate"
export RAPN_RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/rapn-architectures.XXXXXX")"
unzip -q "$RAPN_ROOT/docs/assets/interactive/tutorial-inputs.zip" -d "$RAPN_RUN_DIR/tutorial-inputs"
cd "$RAPN_RUN_DIR/tutorial-inputs"
python -c "from pathlib import Path; assert Path('mc-battery-100.yaml').is_file(); print('Architecture inputs: ready')"
```

Expected: `Architecture inputs: ready`. Stay in this extracted directory for
all execution and inspection commands below. The six MC files refer to the models
next to them. No ROS environment is required.

These models repeat T2's Drive–Collect–Return sequence up to ten deliveries.
The two batteries contain 100/200 units. Travel time is uniformly sampled from
8 to 12 s on each leg. Collection takes 5 s. Each action succeeds with probability
0.995. The lab initially displays **20 trials per architecture**, with buttons
to reveal ten more or all 100. Inspect partial delivery alongside success.

<!-- test: architecture-run -->
```bash
for energy in 100 200; do
  for design in battery solar rtg; do
    rapn-mc --config "mc-${design}-${energy}.yaml"
  done
done
```

??? example "See expected terminal output (summary)"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    [MC] Summary
    Runs:             100
    Success rate:     0.000
    Failure rate:     0.040
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  50.290000
    P95 final time:   55.025000
    Output dir:       <checkout>/rapn-mission.dMYnT0/tutorial-inputs/results/battery-100
    ```

    Six configurations each complete 100 trials: 600 trials in total. Progress
    bars and sampled `COMPLETION FAILED` messages are expected. Results are saved
    under `results/battery-100`, `results/solar-100`, `results/rtg-100` and their
    `-200` counterparts. These configurations disable HTML and plots.

Read the results from the same directory:

<!-- test: architecture-results -->
```bash
python - <<'PY'
import csv
from pathlib import Path
for energy in (100, 200):
    for design in ("battery", "solar", "rtg"):
        with (Path("results") / f"{design}-{energy}" / "summary.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        successes = sum(row["status"] == "completed" for row in rows)
        print(f"{design}-{energy}: {successes}/{len(rows)} successful missions")
PY
```

??? example "See expected output"

    ```text
    battery-100: 0/100 successful missions
    solar-100: 0/100 successful missions
    rtg-100: 85/100 successful missions
    battery-200: 0/100 successful missions
    solar-200: 40/100 successful missions
    rtg-200: 85/100 successful missions
    ```

These small models are educational examples, **not the RA-L S1-S3 models**.
The solar/RTG designs use prescribed net battery drain. They do not model
weather, charging dynamics, source mass or cost. All three designs use the same timing distribution. See the in-page assumptions before interpreting a comparison.

Mission success requires ten samples. Mean delivered samples counts partial
missions too, so it remains informative when no architecture reaches the goal.
Pointwise Wilson intervals are not tests of differences between architectures.

## Maintenance

Follow the [maintenance commands in the first mission](09-interactive-mission.md#maintenance-regenerate-the-recordings).
They explicitly return to `RAPN_ROOT`, install development dependencies and disable
unrelated pytest plugins. The one generator refreshes both labs. Expected final
message: `Tutorial data: 144 seeded mission replays and 600 MC runs generated`.
The following test run should pass without skips.

Use the **Back to the tutorial and local commands** link at the top of the full-page
lab to return here. For local preview follow [the website guide](../pages.md).

---

[All tutorials](00-roadmap.md) - [Previous: T2. Rover mission and energy](09-interactive-mission.md) - [Next: T4. Define a model](01-model-definition.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
