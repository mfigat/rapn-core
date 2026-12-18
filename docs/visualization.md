# Graphviz model visualization

`rapn-draw` renders RAPN structure and optional execution snapshots using
Graphviz. This is separate from the interactive Pygame mode: `rapn-draw` is for
static model/execution diagrams, while `rapn-pygame` renders a configurable
system/environment scene.

## Basic use

```bash
rapn-draw net.yaml
```

By default RAPN writes initial and final snapshots to `generated/` and executes
10 steps before the final snapshot.

Useful variants:

```bash
# Initial structure only
rapn-draw net.yaml --snapshot initial

# Run longer before the final snapshot
rapn-draw net.yaml --snapshot final --steps 200

# Show more semantic annotations
rapn-draw net.yaml --detail-level full

# Open the rendered graph after generation
rapn-draw net.yaml --view
```

## Detail controls

The CLI can selectively expose:

- resource places and resource-error state;
- guards and action updates;
- read dependencies inferred from guards/action expressions;
- resource rates and limits;
- priorities and probabilities;
- inhibitor arcs;
- active-transition timing information.

Run `rapn-draw --help` for the complete switch list.

## Video generation

For short debugging runs, snapshots can be assembled into a video:

```bash
rapn-draw net.yaml --video --steps 100 --video-step 2 --video-fps 10
```

Video generation requires `ffmpeg`. Use `--video-keep-frames` when individual
rendered frames are also useful for inspection.

## Dependencies

Install the visualization extra and the Graphviz system executable:

```bash
pip install -e ".[viz]"
sudo apt install graphviz
```

See [Installation](installation.md) for optional system dependencies.

## Replay versus a new simulation

| Tool | Purpose | Data source |
| --- | --- | --- |
| `rapn-draw` | Annotated structure and snapshots | Model; simulation for final snapshot |
| `rapn-draw --video` | Diagnostic PNG sequence encoded with FFmpeg | A new simulation |
| `rapn-animate MODEL --trace trace.json --output movie.mp4` | Fixed-layout Manim replay | One previously recorded realization |
| `rapn-pygame` | Interactive system/environment scene | Live simulation and scene bindings |

The legacy `--video` path runs its own simulator. Its stochastic result need not
match the separately generated final diagram or an earlier report. Its existing
sampling is unchanged: `--video-step N` samples simulation steps, `--video-fps`
sets image playback rate, and neither changes model `delta_t`. The initial frame
is included; a step budget not divisible by the sampling interval need not yield
an extra final frame. Simulator termination and a requested step limit differ.
Each export now uses fresh working frames and an explicit frame count. With
`--video-keep-frames`, the usual `<name>_frames` directory is retained when free;
collisions get a unique suffix printed by the command. Existing files are kept.
Failed FFmpeg runs preserve the previous movie and clean only their own temporary
workspace; requested kept frames remain available for diagnosis.

For the exact run used in a report, use [trace replay](tutorials/06-trace-animation.md).
It requires full JSON, does not simulate, and separates playback speed from FPS.
It supports small fixed layouts and recorded states/events, not every annotation
available in Graphviz. No Pygame replay/synchronization is implied.
