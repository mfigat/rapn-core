# T3. Compare architectures

**Introduction (Beginner)** | [All 15 tutorials and learning paths](00-roadmap.md)

A seven-step guide to architecture comparisons and uncertainty.
No installation is needed for the interactive guide. JavaScript replays results
computed by RAPN Core; it does not simulate a second implementation of RAPN.

[Open the lab in a full browser tab](../assets/interactive/index.html?lesson=architectures){ .md-button }

<iframe src="../../assets/interactive/index.html?lesson=architectures" title="Which architecture should you choose?" style="width:100%;height:1250px;border:1px solid #8a9c9c;border-radius:12px" loading="lazy"></iframe>

## Run the same inputs locally

Open a **Bash terminal**. If RAPN is not installed yet, complete the
[first-time environment setup in T2](09-interactive-mission.md#1-activate-rapn-from-its-repository).
Then activate it and unpack a fresh bundle (adjust only the checkout path):

```bash
cd "$HOME/git/rapn-core"
export RAPN_ROOT="$PWD"
source "$RAPN_ROOT/.venv-review/bin/activate"
export RAPN_RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/rapn-architectures.XXXXXX")"
unzip -q "$RAPN_ROOT/docs/assets/interactive/tutorial-inputs.zip" -d "$RAPN_RUN_DIR/tutorial-inputs"
cd "$RAPN_RUN_DIR/tutorial-inputs"
python -c "from pathlib import Path; assert Path('mc-battery-10.yaml').is_file(); print('Architecture inputs: ready')"
```

Expected: `Architecture inputs: ready`. Stay in this extracted directory for
all execution and inspection commands below. The six MC files refer to the models
next to them. No ROS environment is required.

These architecture models deliberately keep their original 3/2/3 s (Battery/RTG)
and 4/2/4 s (Solar) durations and 10/18-unit batteries. They are a separate lesson
from the first mission's new 10/5/10 s energy-budget exercise.

<!-- test: architecture-run -->
```bash
for energy in 10 18; do
  for design in battery solar rtg; do
    rapn-mc --config "mc-${design}-${energy}.yaml"
  done
done
```

??? example "See expected terminal output (summary)"

    Six configurations each complete 50 trials: 300 trials in total. Progress
    bars and sampled `COMPLETION FAILED` messages are expected. Results are saved
    under `results/battery-10`, `results/solar-10`, `results/rtg-10` and their
    `-18` counterparts. These configurations disable HTML and plots.

Read the results from the same directory:

<!-- test: architecture-results -->
```bash
python - <<'PY'
import csv
from pathlib import Path
for energy in (10, 18):
    for design in ("battery", "solar", "rtg"):
        with (Path("results") / f"{design}-{energy}" / "summary.csv").open() as stream:
            rows = list(csv.DictReader(stream))
        successes = sum(row["status"] == "completed" for row in rows)
        print(f"{design}-{energy}: {successes}/{len(rows)} successful missions")
PY
```

??? example "See expected output"

    ```text
    battery-10: 0/50 successful missions
    solar-10: 39/50 successful missions
    rtg-10: 39/50 successful missions
    battery-18: 39/50 successful missions
    solar-18: 39/50 successful missions
    rtg-18: 39/50 successful missions
    ```

These small models are educational examples, **not the RA-L S1-S3 models**.
The solar/RTG designs use prescribed net battery drain; they do not model
weather, charging dynamics, source mass or cost. Duration also varies between
designs. See the in-page assumptions before interpreting a comparison.

The mission contains one sample, so mean delivery and success fraction coincide.
A multi-sample mission is needed to demonstrate partial-delivery utility.
Pointwise Wilson intervals are not tests of differences between architectures.

## Maintenance

Follow the [maintenance commands in the first mission](09-interactive-mission.md#maintenance-regenerate-the-recordings).
They explicitly return to `RAPN_ROOT`, install development dependencies and disable
unrelated pytest plugins. The one generator refreshes both labs. Expected final
message: `Tutorial data: 36 deterministic replays and 300 seeded MC runs generated`.
The following test run should pass without skips.

Use the **Back to the tutorial and local commands** link at the top of the full-page
lab to return here. For local preview follow [the website guide](../pages.md).

---

[All tutorials](00-roadmap.md) | [Previous: T2. Rover mission and energy](09-interactive-mission.md) | [Next: T4. Define a model](01-model-definition.md)
