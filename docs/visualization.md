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
