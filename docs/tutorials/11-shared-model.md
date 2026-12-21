# T13. One model, three workflows

**Build (Expert)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Use one repeated sample-return YAML in a terminal, Pygame and Monte Carlo. Identify which files change presentation or experiment settings and which define the robot.

## Before you start

Open a **terminal** (Bash on Linux/macOS, or WSL on Windows) in your RAPN Core
checkout, next to `pyproject.toml`. Complete [installation](../installation.md)
once, then reuse its `.venv` for this tutorial. A wheel installation alone does
not include these repository examples.

```bash
export RAPN_ROOT="$PWD"
source "$RAPN_ROOT/.venv/bin/activate"
python -c "import rapn; print('RAPN environment: ready')"
```

The activation check prints `RAPN environment: ready`. Unless a step explicitly
changes directories, keep this terminal in **`$RAPN_ROOT`**. Code blocks labelled
YAML are file contents, not terminal commands. Run command blocks in order.
Reusing a result directory may replace its files. Choose a new output directory
to preserve an earlier run.

“One model, three workflows” means loading the same RAPN YAML in a terminal,
in a Pygame scene, and in a Monte Carlo experiment. The clients choose how to
run or display it. They do not each implement a different robot.

We return to T2's sample-return mission and let it repeat. A 100-unit battery
must support a five-sample goal. Return increments Delivered and restores Ready.
Travel duration varies from 8 to 12 seconds independently on each leg. Collection
takes 5 seconds. The GUI is intentionally slow so that you can inspect each stage.

## 1. Prepare the shared inputs

```bash
python examples/mission_lab/prepare.py --output generated/mission-lab-t13
```

??? example "See the generated inputs"

    ```text
    Mission, run, scene, MC and campaign inputs written to: generated/mission-lab-t13
    ```

Open `mission.yaml`, `run.yaml`, `scene.yaml` and `mc.yaml`. The latter three
all point to `mission.yaml`. They configure execution, rendering and statistics,
respectively. Use a new output directory if you already generated this project.

## 2. Follow the mission in the terminal

```bash
rapn --config generated/mission-lab-t13/run.yaml
```

The terminal prints the marking after each step. Watch `Delivered` increment
when Return finishes, `Ready` reappear and energy decline on the next trip.
With this budget the five-sample goal is infeasible. A stop with two delivered
samples is partial delivery, not a simulator error. Random travel draws can
change the exact final energy/time between standalone runs.

??? example "See terminal output structure"

    The printed fields include these entries (other markings omitted):

    ```text
    'Ready': 1, 'AtSample': 0, 'Collected': 0, 'Delivered': 0, 'Failed': 0, 'energy': 100
    ```

    At subsequent Return completions, `Delivered` advances to 1 and then 2.
    The command reports files under
    `generated/mission-lab-t13/single-run/trace_mission/`.

## 3. Inspect the same mission in Pygame

```bash
python -m pip install -e '.[pygame]'
rapn-pygame generated/mission-lab-t13/scene.yaml
```

Space starts/pauses, S advances one step and R resets. The default playback is
two simulation steps per real second. Use +/− to change playback speed. Q/Esc
closes the window. The displayed position is a symbolic task-state view, not a
physical rover trajectory. Compare the energy chart with Drive/Collect/Return.

![Recorded Pygame rendering of the repeated mission](../assets/tutorials/sample-mission.gif)

*Actual offscreen renderer frames. GIF playback is accelerated. Random durations
mean separate standalone runs need not have identical time/energy histories.*

## 4. Evaluate the same model with Monte Carlo

```bash
python -m pip install -e '.[viz]'
rapn-mc --config generated/mission-lab-t13/mc.yaml
xdg-open generated/mission-lab-t13/mc-results/report.html
```


??? example "See the shared-model Monte Carlo summary"

    ```text
    [MC] Summary
    Runs:             40
    Success rate:     0.000
    Failure rate:     0.000
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  38.312500
    P95 final time:   54.000000
    Output dir:       <checkout>/generated/mission-lab-t13/mc-results
    Analysis CSV:     <checkout>/generated/mission-lab-t13/mc-results/parameter_effects.csv
    HTML report:      <checkout>/generated/mission-lab-t13/mc-results/report.html
    ```

There are 40 trials: initial energy 50/100 and 20 repetitions each. The model's
capacity stays 100. Open **Runs** and compare `Delivered` and energy, then group
by initial energy. The seeded MC runner controls both random streams. Its batch
is repeatable, while an unseeded standalone GUI run is another realization.

The charger models generated beside `mission.yaml` are explicit extensions for
[T11](05-campaigns.md#sample-return-with-charger-policies). They add Recharge and
compare threshold/rate choices. They are not silently substituted in the three
commands above. None of these teaching runs reproduces the RA-L campaign.


---

[All tutorials](00-roadmap.md) - [Previous: T12. Build a modular model](07-battery-modules.md) - [Next: T14. Your own model and study](08-external-projects.md)
