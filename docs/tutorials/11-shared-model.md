# T13. One model, three workflows

**Build (Expert)** | [All 15 tutorials and learning paths](00-roadmap.md)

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

The sample-return project maintains its graph in `examples/sample_return/net.yaml`.
The generator writes explicit variants and a manifest of parameter differences.
Headless execution, Pygame, and a campaign all use those generated inputs.

## 1. Generate and validate the shared inputs

Run in the activated terminal from the checkout root. The output directory must
not exist; choose a different name if you already ran this exercise.

```bash
python examples/sample_return/validate_example.py --output generated/sample-return
```

??? example "See the validation result"

    The terminal prints a JSON object and saves `generated/sample-return/validation.json`.
    Its `nominal` entry has 17 states, time 8, `Delivered=1`, energy 4.
    Its `limited` entry has 11 states, time 5, `Delivered=0`, energy 2.
    It also checks nine speed/initial-energy combinations. An assertion failure
    would indicate disagreement between the compared execution paths.

## 2. Run the nominal model headlessly

```bash
rapn --config generated/sample-return/run-nominal.yaml
```

??? example "See the single execution"

    The final marking contains `Delivered=1` and `energy=4` at time 8.
    The command reports its trace directory. Inspect the CSV files there; the
    separately generated `trace-nominal.json` is the validation script's state list.

## 3. Inspect the limited model in Pygame

```bash
rapn-pygame generated/sample-return/scene-limited.yaml
```

??? example "See the limited mission"

    Press Space to start. The rover collects the sample but cannot start Return:
    only 2 energy units remain and Return requires 6. This is the intended
    limited-budget outcome. Press R to reset, S to step, and Q/Esc to close.
    Close the window before issuing the next terminal command.

![Actual shared-model Pygame scene at its limited-energy endpoint](../assets/tutorials/pygame-shared-model.png)

## 4. Run the campaign and inspect its report

```bash
rapn-campaign --config generated/sample-return/campaign.yaml
```

??? example "See the campaign result"

    The campaign completes 120 trials and prints each scenario's run count,
    success rate and output directory, followed by the path to `campaign_summary.csv`.
    Open `index.html` beside that CSV for the overview. The complete reporting
    setup, local HTTP server and scenario panels are explained in
    [T11. Graphical campaign reports](05-campaigns.md#generate-a-campaign-dashboard-with-scenario-reports).

## What the comparison establishes

Validation compares 17 nominal and 11 limited states between the headless simulator
and Pygame adapter, including time zero. With initial energy 18, delivery occurs at
time 8 with 4 remaining. With initial energy 10, collection finishes at time 5 with
2 remaining, insufficient for the return cost of 6. The scene is symbolic; its
screen coordinates do not define additional physical dynamics.

The default campaign performs 120 trials: three travel profiles, two initial
energies, and 20 repetitions. The three profiles retain one graph and use
completion probability 0.92 instead of the deterministic runs' probability 1.
The example README documents generation of a separate 6,000-trial configuration.
Use a new destination when generating inputs again.

| Material | Purpose | Trials |
| --- | --- | ---: |
| Interactive architecture lab | Prerecorded teaching data for battery/solar/rtg | 300 |
| Shared sample-return quick campaign | Runnable introduction with A/B/C profiles | 120 |
| Full SoftwareX configuration | Separate reproducibility experiment | 6,000 |
| RA-L companion S1-S15 | Research protocols; full execution requires separate verification | 58,000 planned |

Browser tutorials replay saved engine data; they do not execute the RAPN engine in
JavaScript. A quick demonstration does not establish reproduction of the larger
experiments.

**Exercise:** use the generated fixed-distance speed variants at initial energy 24.
For speeds 1, 1.5, and 2, both travel duration and power derive from the same speed.
Which delivers by time 6? Which retains a positive reserve? Read `validation.json`
and explain why these are different design requirements.

Continue with [report inspection](05-campaigns.md) and
[charging admission](07-battery-resource-limits.md).

---

[All tutorials](00-roadmap.md) | [Previous: T12. Build a modular model](07-battery-modules.md) | [Next: T14. Your own model and study](08-external-projects.md)
