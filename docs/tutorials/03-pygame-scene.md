# T6. Connect a Pygame scene

**Explore (Intermediate)** - [All 15 tutorials and learning paths](00-roadmap.md)

**What you will learn:** Connect RAPN markings to a scene and inspect the sample-return rover interactively. Optional physics and multi-robot exercises show the same state-to-rendering mechanism.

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
    The terminal remains occupied until you close it. Close one scene before
    launching the next. A desktop display is required.

![Actual Pygame robot scene after 20 simulation steps](../assets/tutorials/pygame-robot.png)

*Rendered by the actual Pygame client after 20 steps with the supplied scene.
The screenshot uses an offscreen display. Normal window borders vary by OS.*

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

## Follow the sample-return rover

Before exploring the physics examples, open the rover from T2. It shares the
mission sequence used throughout the tutorials and illustrates the task/resource
modeling approach of the RA-L article. It is an educational example, not one of
the published experimental scenarios.

```bash
python examples/mission_lab/prepare.py --output generated/mission-lab-t6
rapn-pygame generated/mission-lab-t6/scene.yaml
```

Space starts/pauses, S steps, R resets, +/− changes playback speed and Q/Esc closes.
The rover moves continuously along a schematic route while Drive or Return is
executing, and waits at the sample during Collect. Its position follows the
recorded start time and sampled duration of the task. It is not a physical
navigation model. The viewer uses `mission-view.yaml` with a 0.02 s time step
and 50 steps/s. The CLI and Monte Carlo inputs keep their original 0.5 s step.
Inspect Delivered and energy between trips. This finite-energy run can stop
before the five-sample goal when it cannot reserve the next task.

If you generated this directory with an older checkout, generate a fresh one
(e.g. `--output generated/mission-lab-t6-smooth`) and open its `scene.yaml`.

![Actual repeated-mission Pygame recording](../assets/tutorials/sample-mission-poster.png){ .rapn-animation data-animation="sample-mission.gif" loading="lazy" decoding="async" width="960" height="615" }

*Recorded renderer frames. Motion follows task progress along a schematic route.*

## 4. Main tutorial example - mass-spring-damper

The recommended example for learning how RAPN and Pygame fit together is:

```bash
rapn-pygame examples/pygame/02_mass_spring_damper/scene.yaml
```

??? example "See the mass-spring-damper result"

    Press Space. The mass oscillates and the `x`/`v` chart shows damped motion.
    Select a parameter with 1-4 or the left/right arrows. Use up/down to change
    it. Reset before comparing another parameter choice. Close with Q/Esc.
    This is a graphical result, so no numerical success message is expected.

![Actual animated mass-spring-damper renderer output](../assets/tutorials/mass-spring-poster.png){ .rapn-animation data-animation="mass-spring.gif" loading="lazy" decoding="async" width="768" height="492" }

*Actual offscreen renderer frames over 16 simulated seconds, played at an illustrative speed. The model updates velocity before position.*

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
state. It does not implement the dynamics.**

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

This optional example explores hybrid supervision and numerical state updates.
The feedback controller is explicitly programmed in the model. RAPN schedules
and evaluates it. For the main mission/resource workflow, continue from the rover
to [Monte Carlo experiments](04-monte-carlo.md).

After the mass-spring-damper example, try:

```bash
rapn-pygame \
  examples/pygame/03_inverted_single_pendulum_supervisor/scene.yaml
```

??? example "See the cart swing-up and balance result"

    Press Space. The pendulum starts motionless **below** the cart pivot.
    A short cart acceleration initiates motion. The controller swings the
    pendulum up, catches it near upright and brings the cart back to the center.
    `balance_mode` changes from 0 (swing-up) to 1 (balance).
    `Balanced=1` means the tight settling tolerances have held for three seconds.
    **Control continues after Balanced**: the animation is not frozen to imitate balance.
    Press **J/L** to push the cart left/right and observe recovery. Each press
    applies an external acceleration pulse of ±8 m/s² by default, decaying with a 0.15 s
    time constant. Select **3**, then **↑/↓**, to set its strength from 0 to
    20 m/s² in steps of 1. Repeated presses can exceed the controller’s recovery range.
    Press **2**, then **↑/↓**, to change the target cart position in 0.2 m steps
    within ±0.8 m. Press **1**, then **↑/↓**, to perturb the angle by 0.1 rad.
    Angle editing is a state perturbation. J/L acts through the dynamics. R returns
    to the hanging initial state. Space starts/pauses, Q/Esc closes.

![Cart starting below the pivot, swinging up and holding upright](../assets/tutorials/cart-stages.png)

*Three actual renderer states: initial hanging position, swing-up, and continued
closed-loop balance. The simulation keeps running after Balanced becomes 1.*

![Actual cart swing-up and continued balancing](../assets/tutorials/cart-balance-poster.png){ .rapn-animation data-animation="cart-balance.gif" loading="lazy" decoding="async" width="960" height="615" }

The controller first regulates pendulum energy while keeping the cart near the
center, then switches to local state feedback near upright. This follows the
[energy-shaping and local balancing approach in the MIT Underactuated Robotics notes](https://underactuated.mit.edu/acrobot.html).
The numerical parameters below are tested for this repository's model.

The acceleration-controlled cart uses `x'' = a` and
`theta'' = (g*sin(theta) - a*cos(theta))/length - damping*omega`, with
semi-implicit Euler updates every 0.02 s and controller acceleration limited to ±15 m/s². External J/L pulses are added
after that limit and affect both cart and pendulum dynamics.
There is no direct pendulum torque and no forced position reset. Success means
angle ≤0.002 rad, angular speed ≤0.005 rad/s, cart position error relative to `cart_target` ≤0.005 m and cart
speed ≤0.005 m/s in absolute value, continuously for three seconds. The
controller remains active and clears Balanced if a perturbation breaks these bounds.
A separate RailLimit transition reports failure if the cart reaches ±2 m.
This is an illustrative numerical model, not a physical hardware validation.

For stabilization only from a small initial angle, use `scene-balance.yaml`.
The original unsuccessful swing-up supervisor is retained as `scene-legacy.yaml`.

## Double pendulum: start hanging, swing up and balance

```bash
rapn-pygame examples/pygame/04_inverted_double_pendulum_supervisor/scene-swingup.yaml
```

Press **Space**. Both links start motionless **below** the cart. `SwingUp`
executes an eight-second cart acceleration plan, then `Balance` takes over near
upright. Both joint angles and velocities evolve through the coupled nonlinear
plant equations throughout the maneuver.

![Double pendulum starting below the cart, swinging up and recovering from a push](../assets/tutorials/double-swingup-poster.png){ .rapn-animation data-animation="double-swingup.gif" loading="lazy" decoding="async" width="960" height="615" }

The recording starts from rest below the cart, applies a rightward push at
20 s, and changes the target to 0.3 m at 24 s. The controller keeps running
after the settling indicator turns green.

- **J/L**: push left/right, with a default peak acceleration of **4 m/s²**.
- **4**, then **↑/↓**: adjust push strength from **0 to 20 m/s²**, in steps of 1.
- **1/2**, then **↑/↓**: directly perturb a link angle by **0.05 rad**.
- **3**, then **↑/↓**: adjust target cart position in 0.1 m steps within ±0.5 m.
  The target is used by the balancing controller after swing-up.
- **R** resets both links to the hanging state. **Space** starts/pauses.

A push decays with a 0.15 s time constant. A new press replaces its amplitude.
It does not teleport the cart or set a pendulum angle. Direct angle editing
is a separate experimental control. Try stronger pushes after reaching upright.

**Scope of this example:** the swing-up uses an offline planned acceleration
sequence for this plant and hanging initial state. It is open-loop during those
eight seconds and does not replan after arbitrary disturbances. The upright
phase uses state feedback. `CaptureFailed` reports a missed handover, and
`RailLimit` reports travel outside ±4 m. Large pushes during swing-up can spoil
the maneuver. Reset with R. This is not a general recovery controller.

The plan is inspectable in `swingup-acceleration.csv` alongside the model. The
YAML applies these accelerations to the simulated plant. It does not replay
positions or force the links into the target pose. The repository file
`examples/pygame/04_inverted_double_pendulum_supervisor/BALANCE.md` documents the
equations, feedback design and trajectory planning.

### Feedback during double-pendulum swing-up

This separate example adds feedback **throughout the swing-up**, while keeping
the original open-loop example above for comparison:

```bash
rapn-pygame examples/pygame/04_inverted_double_pendulum_supervisor/scene-feedback.yaml
```

Press **Space**, then **J/L** while the links are still swinging. Start with the
default push strength of 4 m/s². The cart has **8 m of travel, from -4 m to +4 m**,
in all three double-pendulum scenes. The drawing scale keeps the full rail visible.

![Double pendulum correcting a push during swing-up and then balancing](../assets/tutorials/double-feedback-poster.png){ .rapn-animation data-animation="double-feedback.gif" loading="lazy" decoding="async" width="960" height="615" }

*Actual RAPN execution with a 4 m/s² rightward push at 3 s during swing-up, then
a stronger 20 m/s² push at 20 s after stabilization. The recording continues
until the model regains sustained balance. Playback starts on click.*

`TrackSwingUp` compares the actual cart and link states with a nominal reference.
At each 0.005 s step, it calculates a feedback correction and adds it to the
nominal cart acceleration. The total control input is limited to ±15 m/s².
The external push is added separately. The actual physical state evolves through
the nonlinear plant equations and is never replaced with the reference state.

At 8 s the model hands over to upright `Balance`, subject to the same capture
check. `tracking_error` displays the largest angular tracking error during
swing-up, then the largest angle from upright during balance. `feedback_correction`
shows the swing-up correction, then the balancing control input.

The controller uses time-varying LQR gains designed around the nominal maneuver.
The gains and reference are prepared in advance, but the control correction is
computed from the current state during execution. This is **feedback trajectory
tracking**, not online trajectory replanning or recovery from arbitrary states.
Large disturbances can still exceed the controller's recovery range. Press **R**
to reset after `CaptureFailed` or `RailLimit`.

Regression tests cover pushes of ±4 m/s² at 1, 3, 5 and 7 s, at time steps of
0.005 and 0.0025 s, and opposing initial angle offsets of ±0.1 rad. Both directions of a stronger 20 m/s² push after stabilization are also tested.
Each push case is a separate execution. These checks do not establish global stability.
With feedback disabled, the same rightward push at 3 s fails the maneuver.

For **local stabilization only**, keep using:

```bash
rapn-pygame examples/pygame/04_inverted_double_pendulum_supervisor/scene-balance.yaml
```

That scene starts slightly away from upright and has the same push controls.
The older `scene.yaml` remains a separate, simplified supervisor demonstration.

### What does the Petri net actually control?

These are **extended timed RAPN models with numerical action updates**, rather
than ordinary place/transition nets containing only integer token counts.
For the single pendulum, the `Running` token enables `SwingUp` or `Balance`.
Guards select the mode and `RailLimit` can consume that token to report failure.
The selected transition's `action_updates` evaluate the controller, integrate
the physical state, and update drawing coordinates. The double-pendulum balance
example uses one repeated `Balance` transition and a separate `RailLimit`.

The engine executes this YAML model even without Pygame. Pygame renders its
state and changes input markings when keys are pressed. It contains no hidden
pendulum controller. However, the feedback law is explicitly programmed in the
transition equations: token flow alone does not discover or synthesize it.
Controller and simulated plant currently live in the same transition. Both
examples assume an ideal cart acceleration actuator, not a force-driven cart
with motor dynamics, friction and actuator tracking errors.

## Find a working pendulum parameter pair

The following **separate fixed-pivot, torque-controlled pendulum** provides a
failed/successful swing-up comparison. Unlike the cart exercise, its pivot does
not move.
Its equation is `omega' = g*sin(theta) - damping*omega + torque`, with semi-implicit
Euler updates at 0.02 s and torque limited to ±25. An energy-based swing-up rule
switches to PD balance near upright. All constants are illustrative.

```bash
rapn-pygame examples/pygame/03_inverted_single_pendulum_supervisor/scene-study.yaml
```

After opening the window, **press ↑ once**: the selected `swing_gain` increases
from 0 to 0.5. **↓ decreases it** by 0.5. With zero gain the pendulum will not
rise. Leave `balance_gain=25`, then press **Space** to start the working pair.

Keys 1/2 (or ←/→) select swing/balance gain. ↑/↓ changes the selected value.
Space pauses/resumes, S advances one step, and Q/Esc closes. R resets the
simulation **and the gains**, so press ↑ again after resetting. Parameters can
also be changed during a run, but use a fresh reset to compare initial settings.
For a reproducible comparison, close the GUI and execute the supplied grid:

```bash
rapn-mc --config examples/pygame/03_inverted_single_pendulum_supervisor/mc.yaml \
  --output-dir generated/pendulum-study
xdg-open generated/pendulum-study/report.html
```

??? example "See the pendulum parameter-study result"

    Captured summary (wall time and checkout paths omitted):

    ```text
    [MC] Summary
    Runs:             6
    Success rate:     0.667
    Failure rate:     0.333
    Timeout rate:     0.000
    Deadlock rate:    0.000
    Mean final time:  19.290000
    P95 final time:   40.020000
    ```

This is a deterministic six-point grid, one run per setting. Its 4/6 success
fraction describes tested settings, not a reliability estimate. Zero swing gain
fails at both balance gains. Gains 0.5/1.5 succeed at balance gains 12/25 for the
specified initial state. Success requires `abs(theta)<=0.05` and `abs(omega)<=0.1`
continuously for two model seconds before Finish can produce Done.

The selected pair (0.5, 25) is saved in `tuned.yaml`, which includes the same
model and overrides only two gains. Open it:

```bash
rapn-pygame examples/pygame/03_inverted_single_pendulum_supervisor/scene-tuned.yaml
```

![Actual tuned pendulum recording](../assets/tutorials/pendulum-tuned-poster.png){ .rapn-animation data-animation="pendulum-tuned.gif" loading="lazy" decoding="async" width="768" height="492" }

*Actual offscreen renderer frames, accelerated playback. This validates the
specified numerical example, not arbitrary starting states or physical hardware.*

## Multiple robots from one subnet definition

The generator below instantiates the same robot motion rule five times inside
**one RAPN model**, with distinct names, positions, speeds and headings:

```bash
python examples/pygame/05_bouncing_robots/prepare.py \
  --count 5 --seed 42 --output generated/bouncing-robots
rapn-pygame generated/bouncing-robots/scene.yaml
```

??? example "See the generated robot model"

    ```text
    Created 5 robot subnets in generated/bouncing-robots/net.yaml and scene.yaml (seed 42)
    ```

Each copy has its own `rN_moving` token, position, velocity and radius.
`Move_rN` consumes and returns that token and advances only that robot. The
generator merges these copies into one flat marking and transition list, sharing
`dt` and arena bounds. This is composition by distinct names, not a nested
subnet interpreter or one process per robot. Independent robot transitions can
run concurrently in simulated time because they do not compete for tokens.

Space plays/pauses all robots, S advances the whole net one step, R resets,
+/− changes playback speed, and Q/Esc closes.

### Choose 5, 10 or 20 robots

`--count` accepts integers from 1 to 20. The number is a **generation parameter**:
it creates that many robot subnets in `net.yaml` and that many objects in
`scene.yaml`. Changing only the drawing objects does not add simulated robots.
Generate separate directories to preserve earlier runs:

```bash
python examples/pygame/05_bouncing_robots/prepare.py \
  --count 10 --seed 42 --output generated/bouncing-robots-10
rapn-pygame generated/bouncing-robots-10/scene.yaml
```

```bash
python examples/pygame/05_bouncing_robots/prepare.py \
  --count 20 --seed 42 --radius 14 --output generated/bouncing-robots-20
rapn-pygame generated/bouncing-robots-20/scene.yaml
```

`--radius` sets the body radius (14 by default). For example, use `--radius 24`
in a fresh directory for larger robots. Each robot stores its radius in
`rN_radius`. The model and scene use that same value. Edit `rN_x`, `rN_y`,
`rN_vx` and `rN_vy` to choose individual initial states, keeping the complete body
inside the arena. The radius must be positive and smaller than half the arena's
shorter dimension. The generator refuses to overwrite an existing directory.

![Actual 5-, 10- and 20-robot scenes](../assets/tutorials/robots-populations.png)

*The same subnet instantiated with three population sizes. The timeline displays
the first five robots and the chart displays r1 for readability. All robots run.*

![Actual five-robot renderer recording](../assets/tutorials/robots-poster.png){ .rapn-animation data-animation="robots.gif" loading="lazy" decoding="async" width="960" height="615" }

![Actual twenty-robot renderer recording](../assets/tutorials/robots-20-poster.png){ .rapn-animation data-animation="robots-20.gif" loading="lazy" decoding="async" width="960" height="615" }

### Bounce when the body touches a wall

The model's arena spans x=50…700 and y=50…580. For a robot of radius `r`, its
center must stay within x=50+r…700−r and y=50+r…580−r. With radius 14, those
intervals are x=64…686 and y=64…566. The scene translates both the arena and
robots downward by the same amount to leave room for the status panel.

![Radius-aware contact with the right wall](../assets/tutorials/robot-wall-contact.png)

At contact, the normal velocity component reverses. The robot then travels the
remaining distance of the simulation step back into the arena. Corner impacts
reverse both components. This preserves speed and handles multiple crossings
in one step. It does not clamp the robot into a wall. Heading markers remain
inside the circular body and point along its velocity.

Robots do not collide with each other. This is concurrent deterministic motion,
not a demonstrated chaotic system or a reproduction of the paper's cooperating
rover experiments. All position updates happen in RAPN. Pygame reads the markings.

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
python -m pip install -e '.[dev]'
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q tests/test_pygame_examples.py
```

The test run should finish with a passed-test summary. It validates offscreen rendering and controls, not your OS window manager. The full GUI can then be checked manually with:

```bash
./scripts/demo/run_pygame_demo.sh
```

## 9. Example progression

For teaching and documentation, use the examples in this order:

1. `examples/pygame/01_robot_scene` - direct state-to-object mapping.
2. `examples/pygame/02_mass_spring_damper` - main tutorial for continuous state and interactive parameters.
3. `examples/pygame/03_inverted_single_pendulum_supervisor` - hybrid supervisory example.

The double-pendulum example remains available in the repository for further
experimentation, but it is intentionally not part of the primary tutorial path.

## Animate the network instead

Pygame depicts the system/environment scene. [Manim trace replay](06-trace-animation.md)
depicts the network and recorded state. It does not replay or synchronize Pygame.

---

[All tutorials](00-roadmap.md) - [Previous: T5. Run a headless model](02-headless-config.md) - [Next: T7. Drive and recharge](07-battery-cycle.md)

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
