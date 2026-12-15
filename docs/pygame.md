# Interactive Pygame simulation

The interactive mode combines RAPN execution with a configurable visual scene.
The environment reads the RAPN marking and can expose selected system or
environment parameters for runtime modification. This corresponds to the
interactive simulation mode described in the RAPN manuscript.

## Install

```bash
pip install -e ".[pygame]"
```

## Run an example

```bash
rapn-pygame examples/pygame/01_robot_scene/scene.yaml
```

Other scenes are indexed in [Examples](examples.md).

A convenience launcher is provided:

```bash
./scripts/demo/run_pygame_demo.sh
```

## Default controls

The Pygame client supports these general controls:

| Key | Action |
|---|---|
| `Space` | pause/resume |
| `S` | execute one simulation step |
| `R` | reset model and scene |
| `Q` or `Esc` | quit |
| `+` / `-` | increase/decrease simulation speed |
| `0` | reset speed to 1× |
| `C` | toggle chart panel |
| `T` | toggle transition timeline |
| `I` | toggle information panel |
| `M` | toggle marking panel |
| `A` | toggle all main panels |

Scene YAML files may define additional controls and parameter-selection keys.

## Long-running GUI sessions

The GUI intentionally keeps only a bounded recent history. Step logs are
trimmed, while execution-log trimming preserves entries for transitions that are
still running so that completion events can update the correct records later.
Blocked and failed transition diagnostic logs are disabled in the Pygame adapter
by default to reduce memory growth.
