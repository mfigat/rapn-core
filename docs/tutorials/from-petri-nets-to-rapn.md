# T1. From Petri nets to RAPN

**Introduction (Beginner)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Read places, tokens and timed actions, then execute a small motion fragment. This is the notation used for the sample-return rover in T2.

**Start here without installing anything.** By the end, you should be able to
explain a place, a transition, a token, a timed action and an energy resource.
Continue to the browser labs T2 and T3 before attempting terminal exercises.

## Read a small net

![A minimal executable Petri net with Ready, Work and Done](../assets/minimal_net_initial.svg)

1. A **place** (circle) represents a condition such as `Ready` or `Done`.
2. A **token** marks the current task state. Initially `Ready` has one token.
3. A **transition** (bar) represents an action. `Work` can start when its input
   requirement is met. It consumes the `Ready` token.
4. A **timed action** remains active for its declared duration. On completion,
   its output arc adds a token to `Done`.

An active action and a token in the next place are different states. While Work
is running, neither Ready nor Done needs to contain the task token.

## Add resources and uncertainty

RAPN also records real-valued quantities such as energy. A driving transition
can consume energy at a declared rate while it runs, and admission checks can
prevent an action whose planned resource demand cannot be met. A guard is an
additional condition for starting an action. Random durations or completion
outcomes let repeated runs represent modeled uncertainty.

These mechanisms answer different questions: **what is enabled, how long does
it take, can the resources support it, and does it succeed?** The
[T2 rover mission](09-interactive-mission.md) makes these ideas visible with a
rover, a net and synchronized energy plots. [T3](10-interactive-architectures.md)
then explains repeated trials. Neither browser lab needs a Python installation.

## Optional: execute a timed example locally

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

Run the following command in that activated terminal:

<!-- test: teaching-timed -->
```bash
rapn examples/teaching/04_timed.yaml --steps 60 --trace-detail full \
  --step-log-interval 1 --save-trace-json --save-trace \
  --no-save-html-analysis --output-dir generated/tutorial-t1
```

??? example "See the result"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    Step 60: time=6.00, enabled=['MoveLeft'], active={}, marking={'idle': 1, 'x': 3.0, 'y': 1.0, 'energy': 8.0, '_resource_error': 0}
    Final marking: {'idle': 1, 'x': 3.0, 'y': 1.0, 'energy': 8.0, '_resource_error': 0}
    Trace data saved to: <checkout>/generated/tutorial-t1/trace_04_timed
    ```

    The terminal lists time, enabled/active transitions and the current marking,
    then reports a trace directory under `generated/tutorial-t1/trace_04_timed/`.
    Open `step_log.csv` to inspect `x` and `idle`, or
    `transition_execution_log.csv` to inspect the two-unit MoveRight actions.
    `trace.json` preserves the detailed recording for optional replay.
    This example moves a discrete position counter. It does not draw a rover window.

Change one duration in a **copy** of the YAML, choose a new output directory and
compare its trace. For a movie of an exact recording, return later to
[T15. Replay recorded executions](06-trace-animation.md). T15 requires additional
rendering software and is not a prerequisite for the beginner path.

---

[All tutorials](00-roadmap.md) - [Next: T2. Rover mission and energy](09-interactive-mission.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
