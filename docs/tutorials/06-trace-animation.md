# T15. Replay recorded executions

**Build (Expert)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Record a rover execution once and render its task/resource history as a movie. Distinguish replay from a new simulation.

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

The optional `rapn-animate` command renders **an existing full JSON trace**. It does
not run a simulation, execute actions, draw random values or evaluate guards.
Start from a source checkout. No private media repository is needed.

## Install the optional renderer

Follow the [Manim installation instructions](../installation.md#optional-manim-replay).
The renderer uses Manim Community, Cairo/Pango, DejaVu Sans and Graphviz's `dot`
executable for a fixed layout. It uses `Text`, not LaTeX. The Python `graphviz`
package and the full `viz` extra are unnecessary for replay.

```bash
python -m pip install -e '.[manim]'
rapn-animate --help
```

??? example "See the installation check"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    usage: rapn-animate [-h] --trace TRACE --output OUTPUT [--watch WATCH]
                        [--speed SPEED] [--fps FPS]
                        model

    Animate an existing full RAPN JSON trace without simulation.
    ```

    `rapn-animate --help` prints usage and the `--trace`, `--output`, `--speed`
    and `--fps` options. Help alone does not verify Manim or system libraries.
    The first render below does. If installation fails, follow the linked OS
    prerequisites before continuing.

## Record the mission once

From the repository root, choose a fresh output directory:

```bash
model=examples/headless/03_resource_accounting/mission.yaml
rapn "$model" --steps 16 --trace-detail full --step-log-interval 1 \
  --save-trace-json --save-trace --no-save-html-analysis --output-dir generated/mission
rapn-animate "$model" --trace generated/mission/trace_mission/trace.json \
  --output generated/mission/mission.mp4
```

??? example "See the recording and movie result"

    Captured terminal excerpt (paths shortened, progress/timing details omitted):

    ```text
    Trace data saved to: <checkout>/generated/mission/trace_mission
    Created generated/mission/mission.mp4
    ```

    The trace command saves `generated/mission/trace_mission/trace.json`.
    The renderer writes `generated/mission/mission.mp4` after its progress log.
    Open that MP4 in a video player: the final state shows `Delivered=1` and
    `energy=4`. The animation below replays this recorded execution. It is not a Pygame scene.


![Mission replay: recorded marking, execution and declared energy range](../assets/showcase/mission-replay.png){ .rapn-animation data-animation="mission-replay.gif" loading="lazy" decoding="async" width="960" height="540" }


There are 17 state samples, including time zero. Drive runs from 0 to 3, Collect
from 3 to 5 and Return from 5 to 8. Energy changes from 18 to 12, 10 and 4.
`Delivered` ends at 1. The energy range `[0, 18]` comes from declared
`resource_limits`. A token is shown only when the corresponding **step sample**
contains it. Execution events can coincide with a sample taken before another
start at that same time. The panel identifies the state sampling time separately.

## Replay without simulating again

```bash
rapn-animate examples/headless/03_resource_accounting/mission.yaml \
  --trace generated/mission/trace_mission/trace.json \
  --output 'generated/mission/slow replay.mp4' --speed 0.5 --fps 30
```

The input trace is unchanged. `--speed` is model-time units per video second.
`--fps` controls image sampling, not simulation `delta_t`. One-second opening and
closing holds freeze the displayed clock. State values use a zero-order hold.
Only the clock advances between observations. Starts, active execution IDs,
completions, enabled states, recorded blocks and failures are distinguished.
Concurrent executions retain their IDs. A `fired_transitions` entry is not
interpreted as a successful completion. A running execution without `end_time`
remains active through the last observation.

## A second example: battery state

```bash
model=examples/monte_carlo/03_battery_charging/net.yaml
rapn "$model" --steps 152 --trace-detail full --step-log-interval 1 \
  --save-trace-json --save-trace --no-save-html-analysis --output-dir generated/battery
rapn-animate "$model" --trace generated/battery/trace_net/trace.json \
  --output generated/battery/battery.mp4 \
  --watch battery --watch charging --watch fully_recharged
```

This produces 153 samples ending at approximately 15.2, with `battery=100` and
`fully_recharged=1`. All four transitions loop through `idle`. The renderer shows
that topology, not a fictional chain of phases. Battery is an `action_updates`
marking variable: 30 is a control threshold and 100 is a cap in `min`, **not** a
pair of declared resource limits. Therefore it gets a numeric state panel, not a
resource-limit gauge. Charger availability is an assumption of this example.
See the [battery tutorial](07-battery-cycle.md) for its unchanged baseline results.


![Battery replay: drive, begin charging, recharge and complete](../assets/showcase/battery-replay.png){ .rapn-animation data-animation="battery-replay.gif" loading="lazy" decoding="async" width="960" height="540" }


*Recorded battery trace, including the final charged state. Playback is one model-time unit per second.*

## Contract, limitations and troubleshooting

- Use full logging from step 0 with consecutive step indices. Missing initial
  states, gaps, non-finite numbers, unknown IDs and incompatible model fields
  are rejected with regeneration guidance. Existing JSON contains four logs.
  CSV is not accepted. No new trace format or engine changes are required.
- Names and the initial state are consistency checks, not proof of model
  identity. Keep the exact YAML (including relative includes), trace, command,
  parameters, source revision and local changes together. A seed alone is not
  enough to reproduce a chosen stochastic realization.
- Relative YAML includes use the existing loader's merge rules. Replay uses its
  data-collection stage only. It does not evaluate expressions. Numeric initial
  markings (including aliases), literal numeric arc weights and consistent
  per-resource display limits are supported. Unknown constructs or ambiguous
  display ranges are rejected where they would misrepresent the topology.
- The MVP targets small networks (up to 24 displayed nodes and four watch/resource
  fields). Inspect your layout: arbitrary dense graphs may be unreadable. Arc
  places are shown as circles, transitions as bars. Resource-only fields use the
  panel. Other non-arc fields require `--watch`. Inhibitors have an open circle.
  failure outputs have red dashed/dotted paths. This is not a layout editor or a
  replacement for Graphviz's complete static annotations.
- Empty blocked/failed logs do not establish that no block/failure happened:
  the JSON does not retain the logging configuration. Reasons are taken from
  recorded diagnostics, never inferred from battery levels. Full reasons remain
  in the original JSON. The `Simulation Termination` meta-event is not a node.
- Video frame sampling can merge events closer than one frame. Their identities
  and times remain in the recorded-event list. Reduce speed or increase FPS to
  see short actions. Physical values are never interpolated.
- Missing Manim gives an installation hint. `--help` works without it. Missing
  `dot` requires the system Graphviz package. Ordinary labels need no TeX.
- A render uses a private temporary directory and replaces the destination only
  after success. An existing movie survives a failed render. MP4 is the only
  output format. No renderer cache or `media/` is left in the current directory.
- There is no burned narrative subtitle track. Text in the image consists of
  diagram labels, state values and the event/status panel. Any later narration
  should use separate subtitle files.

## Verify your result

```bash
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames \
  generated/mission/mission.mp4
ffmpeg -ss 4 -i generated/mission/mission.mp4 -frames:v 1 generated/mission/frame.png
```

??? example "See the expected video metadata"

    ```text
    codec_name=h264
    width=1920
    height=1080
    r_frame_rate=30/1
    ```

    These are the key fields from the default render. Ffprobe also prints a
    frame count. `frame.png` is the frame extracted at video second 4. Open it
    to compare against the original trace.

Expected defaults: H.264, 1920 × 1080, 30 fps. At speed 1 the mission is 10 seconds
and the battery is about 17.2 seconds, including the two frozen holds. Inspect
start, middle, end and action boundaries. Compare numbers against `trace.json`,
not against a separately rerun simulation.

---

[All tutorials](00-roadmap.md) - [Previous: T14. Your own model and study](08-external-projects.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
