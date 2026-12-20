# T6. Connect a Pygame scene

**Explore (Intermediate)** | [All 15 tutorials and learning paths](00-roadmap.md)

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

The Pygame client is a **graphical interpreter of RAPN state**: the RAPN model
remains the source of execution semantics, while the scene file maps marking
values to visible objects, plots, labels, and interactive controls. This mirrors
the interactive-simulation role described in the RAPN research manuscript.

This tutorial first builds a simple moving-robot scene, then uses the
mass-spring-damper model as the main example of coupling continuous RAPN state
to an interactive visualization. A single inverted-pendulum supervisor is shown
as a more advanced follow-up.

## 1. Install the GUI extra

```bash
python -m pip install -e ".[pygame]"
```

## 2. Keep model and scene separate

Recommended structure:

```text
robot_demo/
├── net.yaml
└── scene.yaml
```

The first line of `scene.yaml` connects the scene to the model:

```yaml
model: net.yaml
```

The model path is resolved relative to the scene file.

## 3. Simple example - a robot moving to a target

A working example is:

```text
examples/pygame/01_robot_scene/
├── net.yaml
└── scene.yaml
```

Run it:

```bash
rapn-pygame examples/pygame/01_robot_scene/scene.yaml
```

??? example "See the window and try the controls"

    A robot and target appear with marking, timeline and chart panels.
    Press **Space** to start/pause, **S** for one simulation step and the arrow
    keys to move the target. Observe `poseX` and `poseY` changing in the marking
    and chart. Press **R** to reset and **Q** or **Esc** to close the window.
    The terminal remains occupied until you close it; close one scene before
    launching the next. A desktop display is required.

![Actual Pygame robot scene after 20 simulation steps](../assets/tutorials/pygame-robot.png)

*Rendered by the actual Pygame client after 20 steps with the supplied scene.
The screenshot uses an offscreen display; normal window borders vary by OS.*

### RAPN state used by the scene

The model contains marking variables such as:

```yaml
marking:
  poseX: 150
  poseY: 350
  targetX: 400
  targetY: 400
  max_speed: 5
  reached: 0
```

A transition updates the state:

```yaml
action_updates:
  poseX: "poseX + min(max_speed * delta_t, dist) * (targetX - poseX) / dist"
  poseY: "poseY + min(max_speed * delta_t, dist) * (targetY - poseY) / dist"
```

Pygame does **not** compute the robot motion here. It reads `poseX` and `poseY`
from the RAPN marking.

### Scene window

```yaml
window:
  width: 1280
  height: 820
  fps: 60
  title: RAPN robot navigation
```

### Simulation rate

```yaml
simulation:
  auto_start: false
  steps_per_second: 20
  max_steps: 1000
  stop_when_terminated: true
  history_time_window: 60
```

`steps_per_second` controls the base simulation rate. During execution, `+` and
`-` change the speed multiplier without changing RAPN `delta_t`.

### World and panels

```yaml
world:
  background: [25, 26, 30]
  grid:
    enabled: true
    step: 50
    color: [38, 40, 46]

panels:
  show_marking: true
  show_info: true
  show_enabled: true
  show_active: true
  show_controls: true
  show_timeline: true
  show_chart: true
```

### HUD values

```yaml
hud:
  places:
    - poseX
    - poseY
    - targetX
    - targetY
    - reached
```

Every item should normally be a place/state variable in the RAPN marking.

### Map marking values to graphical objects

Target:

```yaml
objects:
  - id: target
    type: circle
    x: targetX
    y: targetY
    radius: 12
    color: yellow
    label: Target
```

Robot:

```yaml
  - id: robot
    type: robot
    label: R1
    x: poseX
    y: poseY
    radius: 20
    color: blue
```

The key idea is that `x: poseX` means "read the current value of the RAPN place
`poseX`". Constants can also be used, e.g. `radius: 20`.

Supported renderer object types currently include:

```text
robot
circle
label
rect
spring
line
solar_panel
terrain_heightmap
```

### Conditional visualization

```yaml
  - id: reached_label
    type: label
    text: REACHED
    x: 40
    y: 760
    color: green
    visible_if: reached
```

The label is drawn when the referenced marking value evaluates as active/nonzero.

### Plot marking values

```yaml
chart:
  series:
    - poseX
    - poseY
    - dist
  max_points: 300
  height: 230
```

### Plot transition execution

```yaml
timeline:
  transitions:
    - drive
    - reach_target
  max_points: 300
  height: 170
```

Transition names must match names in the RAPN model.

### Let the user modify RAPN marking values

```yaml
controls:
  - {key: right, action: increment, place: targetX, value: 10}
  - {key: left,  action: decrement, place: targetX, value: 10}
  - {key: up,    action: increment, place: targetY, value: 10}
  - {key: down,  action: decrement, place: targetY, value: 10}
```

Available control actions in the current adapter are `set`, `toggle`,
`increment`, `decrement`, `step`, and `reset`.

## 4. Main tutorial example - mass-spring-damper

The recommended example for learning how RAPN and Pygame fit together is:

```bash
rapn-pygame examples/pygame/02_mass_spring_damper/scene.yaml
```

??? example "See the mass-spring-damper result"

    Press Space. The mass oscillates and the `x`/`v` chart shows damped motion.
    Select a parameter with 1-4 or the left/right arrows; use up/down to change
    it. Reset before comparing another parameter choice. Close with Q/Esc.
    This is a graphical result, so no numerical success message is expected.

![Actual mass-spring-damper scene after 80 steps](../assets/tutorials/pygame-mass-spring.png)

*Actual renderer output after 80 steps. The model updates velocity before position.*

The corresponding files are:

```text
examples/pygame/02_mass_spring_damper/
├── mass_spring_damper.yaml
└── scene.yaml
```

### The RAPN model owns the dynamics

The model stores the physical state and parameters directly in the marking:

```yaml
marking:
  Oscillating: 1
  Settled: 0
  x: 3.0
  v: 0.0
  m: 1.0
  k: 2.0
  c: 0.4
  dt: 0.1
```

`UpdateDynamics` performs the state update:

```yaml
action_updates:
  v: "v + (-(k/m) * x - (c/m) * v) * dt"
  x: "x + v * dt"
```

A second transition detects when the motion has settled:

```yaml
- name: StopOscillation
  guard: "x < 0.01 and x > -0.01 and v < 0.01 and v > -0.01"
```

The key point is the same as in the robot example: **Pygame visualizes the RAPN
state; it does not implement the dynamics.**

### Map the RAPN state to the scene

The spring endpoint and mass position are both driven by `x`:

```yaml
- id: spring
  type: spring
  x1: 180
  y1: 380
  x2: x
  x2_scale: 120
  x2_offset: 472
  y2: 380

- id: mass
  type: circle
  x: x
  x_scale: 120
  x_offset: 500
  y: 380
  radius: 28
```

The scene also exposes a chart and transition timeline:

```yaml
chart:
  series:
    - x
    - v
    - Oscillating
    - Settled

timeline:
  transitions:
    - UpdateDynamics
    - StopOscillation
```

### Modify model parameters interactively

The same scene lets the user modify RAPN marking values while the GUI is open:

```yaml
parameter_controls:
  selected_default: x
  previous_key: left
  next_key: right
  increase_key: up
  decrease_key: down
  select:
    - {key: "1", place: x, label: position x, step: 2.0, min: -5, max: 5}
    - {key: "2", place: v, label: velocity v, step: 2.0, min: -5, max: 5}
    - {key: "3", place: k, label: stiffness k, step: 0.5, min: 0, max: 20}
    - {key: "4", place: c, label: damping c, step: 0.1, min: 0, max: 5}
```

This makes the example useful for learning both directions of the coupling:
RAPN state drives the visualization, while selected GUI controls modify RAPN
state and let the user immediately inspect the resulting behavior.

<div class="image-grid" markdown="1">
<figure markdown="1">

![Mass-spring-damper RAPN drawing](../assets/msd_net_initial.svg)

<figcaption>RAPN network used by the mass-spring-damper Pygame example.</figcaption>
</figure>
</div>

## 5. More advanced example - single inverted pendulum supervisor

After the mass-spring-damper example, try:

```bash
rapn-pygame \
  examples/pygame/03_inverted_single_pendulum_supervisor/scene.yaml
```

??? example "See the supervisor scene"

    The window shows a cart, pendulum and supervisory state. Press Space to
    start, inspect `theta`, `energy` and the mode markings, then close with Q/Esc.
    This more advanced example is an exploration, not a guarantee of balance
    for arbitrary parameter changes.

![Actual inverted-pendulum scene after 20 steps](../assets/tutorials/pygame-pendulum.png)

This example combines continuous variables (`cart_x`, `cart_v`, `theta`,
`omega`, `energy`) with supervisory RAPN state (`Idle`, `SwingUp`, `Balance`,
`Balanced`, `Done`, `Failed`). The scene maps geometric quantities onto the cart,
pivot, pendulum link, and mass while also displaying charts, transition timing,
and state labels.

It is a useful next step because it demonstrates a hybrid supervisory model
without making the first Pygame tutorial unnecessarily complicated.

## 6. Built-in keyboard controls

| Key | Action |
|---|---|
| `Space` | pause/resume |
| `S` | one step |
| `R` | reset |
| `Q` / `Esc` | quit |
| `+` / `-` | change simulation speed |
| `0` | reset speed to 1x |
| `C` | chart on/off |
| `T` | timeline on/off |
| `I` | info panel on/off |
| `M` | marking panel on/off |
| `A` | toggle main panels |
| `Page Up/Down` | scroll marking panel |

Scene-specific controls are added on top of these.

## 7. Design rule: state belongs in RAPN, presentation belongs in the scene

Prefer:

```text
RAPN model:
  system/environment state
  task logic
  resource evolution
  guards
  stochastic outcomes
  executable state updates

Pygame scene:
  coordinates mapped from marking
  shapes and labels
  plots/timelines
  user controls
```

Avoid putting mission logic into the renderer. This keeps the same RAPN model
usable in headless execution, interactive simulation, and Monte Carlo analysis.

## 8. Validate scenes without opening a window

The automated suite executes every example scene, renders it with the SDL dummy
display driver, exercises its controls and verifies reset:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q tests/test_pygame_examples.py
```

The test run should finish with a passed-test summary. It validates offscreen rendering and controls, not your OS window manager. The full GUI can then be checked manually with:

```bash
./scripts/demo/run_pygame_demo.sh
```

## 9. Example progression

For teaching and documentation, use the examples in this order:

1. `examples/pygame/01_robot_scene` - direct state-to-object mapping;
2. `examples/pygame/02_mass_spring_damper` - main tutorial for continuous state and interactive parameters;
3. `examples/pygame/03_inverted_single_pendulum_supervisor` - hybrid supervisory example.

The double-pendulum example remains available in the repository for further
experimentation, but it is intentionally not part of the primary tutorial path.

## Animate the network instead

Pygame depicts the system/environment scene. [Manim trace replay](06-trace-animation.md)
depicts the network and recorded state. It does not replay or synchronize Pygame.

---

[All tutorials](00-roadmap.md) | [Previous: T5. Run a headless model](02-headless-config.md) | [Next: T7. Drive and recharge](07-battery-cycle.md)
