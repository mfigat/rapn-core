# T2. Rover mission and energy

**Introduction (Beginner)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Connect the rover scene to its task graph and energy budget. Compare one delivery with repeated sample collection and explain why a mission stops.

A lander delivers a rover to Mars. One known rock sample lies away from the base.
The rover must drive to it, collect it and return. **How much battery energy is enough?**
Start with the scene, then connect the mission to the RAPN net and its Energy place.
Landing, searching for the sample and physical driving dynamics are outside this first model.

[Open the lab in a full browser tab](../assets/interactive/index.html?lesson=mission){ .md-button }

The lab has a **Back to the tutorial and local commands** link at the top.
Read the three illustrated cards in **Mission explanation**, then select
**Explore mission execution**. The execution workspace brings the rover, net and
charts together. Hints appear only there and can be hidden. You can return to the
explanation without losing your selected model. Start with **Play**, or use
**Next time step** to inspect one recorded state.

<iframe src="../../assets/interactive/index.html?lesson=mission" title="Will your robot finish the mission?" style="width:100%;height:1000px;border:1px solid #8a9c9c;border-radius:12px" loading="lazy"></iframe>

## Extend the mission to more samples

Select a **100-unit battery**, then a goal of **5 or 10 samples**. Return now
increments Delivered and restores Ready for another trip. Each travel leg draws
a new duration from the uniform interval around its nominal duration (±2/v s).
The outbound and return draws are independent, so this is travel-time uncertainty,
not a physical map with matched distances. The displayed replay always uses seed 42.

Watch how many complete deliveries fit the battery. The mission stops when its
goal is reached or no next action is feasible. A partly completed trip does not
count as a delivered sample. The timeline shows repeated actions and the graph
shows the accumulated Delivered count. Step-size agreement from the simple
aligned case below does not extend automatically to these random-duration runs.

Instead of selecting parameters manually, [T10](04-monte-carlo.md#from-the-mission-lab-to-an-automatic-study)
runs a parameter study and [T11](05-campaigns.md#sample-return-with-charger-policies)
compares charger policies. Both use this same task sequence.

## What the first model means

| Action | Fixed duration | Standard consumption | Energy needed |
| --- | ---: | ---: | ---: |
| Drive to the sample | T_drive = 10 s | 2 units/s | 20 units |
| Collect the sample | T_collect = 5 s | 1 unit/s | 5 units |
| Return to the lander | T_return = 10 s | 2 units/s | 20 units |

A full mission needs **45 energy units**. With 50 units, delivery finishes at 25 s
with 5 units left. With 30 units, collection ends at 15 s with 5 units left.
The 20-unit Return action cannot start. A blocked return is an expected model outcome.

`Ready`, `AtSample`, `Collected` and `Delivered` are mission states. The robot's
activities are driving outward, collecting and driving back. During an activity,
the previous task token has been consumed and the next one has not yet been produced.
The separate **Energy** place contains a real value rather than a task token.
Energy-rate links account for consumption while actions execute.

The initial simulation step is **Δt = 0.5 s**. Select 0.5, 0.1 or 0.05 s to compare
separately recorded runs: a smaller step gives more observations, not slower
physical actions. All durations in this example align with these steps, so the
endpoints agree. This is not a guarantee for arbitrary models.

Choose **Speed-dependent: 1 + v²** to couple power and travel time over a fixed
10 m distance per drive. Speed `v` stays constant during each run. The generator
sets the literal driving duration to `10/v` and the model evaluates the energy-rate
expression `-(idle_power + drag_factor * v**2)` from the declared constants.

| Speed v | Driving power P(v) | Each driving time | Full-mission energy |
| ---: | ---: | ---: | ---: |
| 0.5 m/s | 1.25 units/s | 20 s | 55 units |
| 1 m/s | 2 units/s | 10 s | 45 units |
| 2 m/s | 5 units/s | 5 s | 55 units |

With 50 units, only the middle speed finishes in this illustrative model.
At fixed speed the energy curve is still linear within each action. It is **power
versus speed**, not energy versus time, that is quadratic. The constant-drain
baseline fixes both power (2 units/s) and driving time (10 s).

The first tutorial uses fixed durations. With **stochastic durations**, each action's
time is sampled from a distribution and can differ between executions, for example
because terrain conditions vary. The [architecture lab](10-interactive-architectures.md)
introduces stochastic success/failure, using separate shorter-duration models.
It does not yet sample durations.

The browser replays RAPN recordings. The scene is a symbolic illustration of action
progress, not a second simulator. Values use illustrative model units, not calibrated
robot measurements.

## Run the same inputs locally

The commands below are for Linux/macOS with Bash, Python 3.10+ and `unzip`.
Use a source checkout of RAPN Core. Initial package installation needs internet access.
Run the steps in order in **the same terminal**. Each run gets a new temporary
folder, so repeating the walkthrough does not overwrite previous results.

### 1. Activate RAPN from its repository

Open the terminal in your RAPN Core checkout, next to `pyproject.toml`.
Reuse the `.venv` from [installation](../installation.md). `.venv-docs` alone
does not contain RAPN.
`unset` clears inherited Python paths in this terminal, so a previously sourced
ROS environment does not leak packages into the tutorial environment. It does not
change your installed ROS packages or shell configuration.

```bash
export RAPN_ROOT="$PWD"
unset PYTHONPATH PYTHONHOME
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pip check
python -c "import rapn; print('RAPN import: OK')"
```

??? example "See expected output (installation details omitted)"

    ```text
    No broken requirements found.
    RAPN import: OK
    ```

### 2. Obtain and unpack the exact tutorial bundle

[Download the complete bundle](../assets/interactive/tutorial-inputs.zip).
It is also included in your checkout. The following commands copy that same ZIP,
unpack it and enter the directory containing `models/` and `data.json`.
`RAPN_ROOT` still points to the repository after changing directory.

<!-- test: mission-unpack -->
```bash
export RAPN_RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/rapn-mission.XXXXXX")"
cp "$RAPN_ROOT/docs/assets/interactive/tutorial-inputs.zip" "$RAPN_RUN_DIR/tutorial-inputs.zip"
unzip -q "$RAPN_RUN_DIR/tutorial-inputs.zip" -d "$RAPN_RUN_DIR/tutorial-inputs"
cd "$RAPN_RUN_DIR/tutorial-inputs"
python -c "from pathlib import Path; assert Path('models/mission-50-standard-dt0p5.yaml').is_file(); print('Tutorial inputs: ready')"
```

??? example "See expected output"

    ```text
    Tutorial inputs: ready
    ```

??? info "Download from the local website instead of copying from the checkout"

    With the [documentation server](../pages.md) running on port 8000, use this
    alternative to step 2 in the activated terminal. The URL includes `/rapn-core/`.

    ```bash
    export RAPN_RUN_DIR="$(mktemp -d "${TMPDIR:-/tmp}/rapn-mission.XXXXXX")"
    curl --fail --location \
      http://127.0.0.1:8000/rapn-core/assets/interactive/tutorial-inputs.zip \
      --output "$RAPN_RUN_DIR/tutorial-inputs.zip"
    unzip -q "$RAPN_RUN_DIR/tutorial-inputs.zip" -d "$RAPN_RUN_DIR/tutorial-inputs"
    cd "$RAPN_RUN_DIR/tutorial-inputs"
    ```

    Expected: a successful download and extraction, followed by a working directory
    containing `models/` and `data.json`. `unzip -q` and `cd` are silent on success.
    If you downloaded in the browser, copy the ZIP from your Downloads folder in
    place of the `curl` command. Do not run both alternatives in the same folder.

### 3. Execute sufficient and limited batteries

Remain in the extracted `tutorial-inputs` directory with `.venv` active.
The 2000-step limit accommodates every downloadable variant, including 0.05 s.

<!-- test: mission-run -->
```bash
rapn models/mission-50-standard-dt0p5.yaml --steps 2000 \
  --output-dir results/sufficient --save-trace --no-save-html-analysis
rapn models/mission-30-standard-dt0p5.yaml --steps 2000 \
  --output-dir results/limited --save-trace --no-save-html-analysis
```

??? example "See expected terminal output (excerpt)"

    Excerpt of the actual output (intermediate steps omitted. Your temporary path differs):

    ```text
    Step 50: time=25.00, enabled=[], active={}, marking={'Ready': 0, 'AtSample': 0, 'Collected': 0, 'Delivered': 1, 'Failed': 0, 'energy': 5.0, '_resource_error': 0}
    Trace data saved to: .../tutorial-inputs/results/sufficient/trace_mission-50-standard-dt0p5
    Step 30: time=15.00, enabled=[], active={}, marking={'Ready': 0, 'AtSample': 0, 'Collected': 1, 'Delivered': 0, 'Failed': 0, 'energy': 5.0, '_resource_error': 0}
    Trace data saved to: .../tutorial-inputs/results/limited/trace_mission-30-standard-dt0p5
    ```

    The limited run completes its computation normally even though Return is
    blocked. Check the actual numerical outcomes with the next command.

### 4. Read and compare the saved outcomes

Still in `tutorial-inputs`, inspect the final row of each CSV trace:

<!-- test: mission-results -->
```bash
python - <<'PY'
import ast
import csv
from pathlib import Path
for case in ("sufficient", "limited"):
    trace = next((Path("results") / case).rglob("step_log.csv"))
    with trace.open() as stream:
        final = list(csv.DictReader(stream))[-1]
    marking = ast.literal_eval(final["marking"])
    print(f"{case}: time={float(final['time']):.1f} s, "
          f"Delivered={int(float(marking['Delivered']))}, "
          f"energy={float(marking['energy']):.1f}")
PY
```

??? example "See expected output"

    ```text
    sufficient: time=25.0 s, Delivered=1, energy=5.0
    limited: time=15.0 s, Delivered=0, energy=5.0
    ```

Equal remaining energy does not mean equal mission success: the second rover is
still at the sample. Open the two `step_log.csv` files to compare intermediate states.
For another battery, drain profile or Δt, use the matching file from `models/`
and a fresh output directory. The lab's **Download the selected model** link identifies
exactly which YAML produced the selected recording.

## Generate a model with your own speed

Return to the source repository with the environment from step 1 still active.
This command keeps duration and consumption consistent. Changing only `v` inside
an existing YAML would leave its literal durations unchanged.

<!-- test: mission-speed-model -->
```bash
cd "$RAPN_ROOT"
export RAPN_SPEED_DIR="$(mktemp -d "${TMPDIR:-/tmp}/rapn-speed.XXXXXX")"
python scripts/validation/build_interactive_tutorials.py   --mission-output "$RAPN_SPEED_DIR/mission.yaml" --speed 2 --capacity 60 --delta-t 0.05
rapn "$RAPN_SPEED_DIR/mission.yaml" --steps 2000   --output-dir "$RAPN_SPEED_DIR/results" --save-trace --no-save-html-analysis
```

??? example "Expected result"

    At `v=2`, each drive takes 5 s and consumes 25 units. Collection takes 5 s
    and consumes 5 units. With 60 units initially, the rover delivers at 15 s
    and retains 5 energy units. The generator prints its destination and refuses
    to overwrite an existing YAML file.

## Maintenance: regenerate the recordings

This section is for maintainers. **Return to the RAPN Core repository**, not the
extracted bundle. In a new terminal, set `RAPN_ROOT` again as in step 1.
The generator refreshes the 144 mission recordings, 600 architecture trials and ZIP.
It does not reproduce the paper experiments.

```bash
cd "$RAPN_ROOT"
source .venv/bin/activate
python -m pip install -e '.[dev]'
python scripts/validation/build_interactive_tutorials.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q tests/test_interactive_tutorials.py
```

??? example "See expected output (progress and sampled failure messages omitted)"

    ```text
    Tutorial data: 144 seeded mission replays and 600 MC runs generated
    ... passed ...
    ```

    No tests should fail or be skipped. The exact count can grow as tests are added.
    `COMPLETION FAILED` messages during generation are sampled outcomes in the
    architecture experiment, not failed tests.

`PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` prevents pytest from importing unrelated installed
plugins. In a shell with ROS 2 sourced, a ROS testing plugin can otherwise fail with
`No module named 'lark'` before RAPN tests even start. RAPN does not require that plugin.
The input hashes and seeds remain in the downloadable data for reproducibility.

---

[All tutorials](00-roadmap.md) - [Previous: T1. From Petri nets to RAPN](from-petri-nets-to-rapn.md) - [Next: T3. Compare architectures](10-interactive-architectures.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
