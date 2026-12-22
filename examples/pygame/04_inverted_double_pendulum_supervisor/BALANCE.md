# Local double-pendulum balance

Run `rapn-pygame examples/pygame/04_inverted_double_pendulum_supervisor/scene-balance.yaml`
from the repository root. Space starts; J/L pushes; 1/2 selects a link angle;
3 selects the cart target; 4 selects push strength; Up/Down changes the
selected value; R resets.

This model stabilizes near upright. It does not swing both links up from below.
The original `scene.yaml` uses a different, simplified demonstration model.

## Plant assumptions

Two serial massless links, each 1 m long, carry 1 kg point masses at their ends.
Both angles are absolute angles from upward vertical. Gravity is 9.81 m/s².
The cart is an ideal prescribed-acceleration actuator: x'' = a. No direct joint
actuation is present. Generalized angular damping is -0.08 omega_i in each
absolute angular coordinate; this is illustrative damping, not a detailed
relative-joint friction model. Screen lengths are 120 pixels per link and cart
position uses 55 pixels per meter.

Let d = theta1 - theta2, c = cos(d), s = sin(d). The coupled equations are:

```text
[2  c] [alpha1] = [2 g sin(theta1) - s omega2² - 2 a cos(theta1) - 0.08 omega1]
[c  1] [alpha2]   [  g sin(theta2) + s omega1² -   a cos(theta2) - 0.08 omega2]
```

The determinant 2-c² is at least 1. Both accelerations are computed from the
same old state, then velocities and angles are advanced by semi-implicit Euler
with dt=0.005 s. Nothing sets angles or velocities to zero upon success.

## Feedback design

State order is z = [x-target, v, theta1, omega1, theta2, omega2]. Linearization at
upright gives A with A[0,1]=A[2,3]=A[4,5]=1 and nonzero angular rows:

```text
A[3,:] = [0, 0,  19.62, -0.08, -9.81,  0.08]
A[5,:] = [0, 0, -19.62,  0.08, 19.62, -0.16]
B      = [0, 1, 0, -1, 0, 0]^T
Q      = diag(8, 5, 120, 12, 120, 12), R = 1
```

Continuous-time LQR gives a_control = clamp(-K z, -15, 15), with:

```text
K = [2.82842712474619, 6.90972953, -201.82254814,
     -13.45109637, 266.13893977, 59.91589799]
```

These constants can be reproduced by solving A^T P + P A - P B B^T P + Q = 0
for the stabilizing P, then K = B^T P. The closed-loop linear poles are
approximately -7.2862, -3.8668 ± 0.8549i, -3.5367, -1.0221 ± 0.5498i.
The nonlinear plant still uses trigonometric dynamics, not this linearization.

J/L sets an external acceleration to ±`push_strength` (default 4 m/s², adjustable
from 0 to 20); it decays with time constant
0.15 s and is added after actuator saturation. This models an external push in
acceleration units, not a specified force in newtons. Key presses do not
teleport the cart. Direct angle editing is separately exposed for experiments.

## Success and limits

`Balanced=1` requires |theta_i|<0.002 rad, |omega_i|<0.005 rad/s,
|x-target|<0.005 m and |v|<0.005 m/s for three seconds. Control continues and
clears the indicator if those bounds are broken. At |x|>=4 m, `RailLimit`
consumes `Running`, clears `Balanced` and sets `Failed`.

Regression tests cover initial angles (0.08,-0.05), (-0.08,0.05), (0.1,0.1)
and (-0.1,-0.1), at dt=0.005 and 0.0025 s, both push directions after settling,
and target changes to ±0.5 m. They do not prove global stability, recovery from
arbitrary disturbances, swing-up, or suitability for physical hardware.


## Hanging-start swing-up

Run `rapn-pygame examples/pygame/04_inverted_double_pendulum_supervisor/scene-swingup.yaml`.
Both absolute angles start at pi and both angular velocities at zero. The same
nonlinear plant is used; only the initial state, controller schedule and drawing
scale differ. This scene uses 100 pixels per link and 55 pixels per meter of
cart travel so that the complete swing fits beside the panels.

`SwingUp` applies 40 constant acceleration segments, each lasting 0.2 s, from
`swingup-acceleration.csv`. The values are embedded in `double-swingup.yaml`;
no external controller or optimizer runs inside Pygame. At 8 s, `Balance`
switches to the local feedback law above. A time comparison with half a timestep
tolerance avoids floating-point drift at segment boundaries.

`CaptureFailed` checks the handover: either angle above 0.25 rad or either
angular speed above 1 rad/s reports failure rather than claiming success.
`RailLimit` and the sustained settling criterion remain active. Neither switch
resets an angle, velocity or cart position.

The offline planner uses bounded nonlinear least squares over the 40 control
values, with terminal angle/velocity errors, cart state, rail excursion penalties
and a small control penalty. A second optimization evaluates the same control
sequence at dt=0.005 and 0.0025 s; an additional dt=0.00125 s rollout checks
the handover. RAPN regression tests run the full experiment at 0.005 and 0.0025 s.
It requires NumPy and SciPy, independently of the
runtime dependencies. Reproduce a plan into a new file from the repository root:

```bash
python scripts/validation/plan_double_swingup.py --output /tmp/double-plan.csv
```

The acceleration sequence is a nominal feedforward swing-up, not a global
feedback policy. The model does not replan if pushed while swinging up. The
balance controller does respond to state deviations after handover. Reset with
R after a failed experiment. Joint-angle editing deliberately changes the state;
J/L only injects acceleration through the plant equations.


## Feedback throughout swing-up

Run `rapn-pygame examples/pygame/04_inverted_double_pendulum_supervisor/scene-feedback.yaml`.
The actual plant is the same nonlinear coupled model. `TrackSwingUp` also advances
a separate nominal reference state with the original acceleration schedule.
Reference variables never overwrite physical state variables.

State order is [cart_position, cart_velocity, theta1, omega1, theta2, omega2].
The controller applies a = clamp(a_nominal - K(t) error, -15, 15). Angular errors
are wrapped to [-pi, pi]. External pushes are added after saturation. Both
control evaluation and integration run in RAPN action updates, including in
headless execution. Pygame only supplies user input and displays the marking.

The design linearizes the semi-implicit discrete plant along the nominal path
at dt=0.005 s using centered differences of 1e-5. A backward discrete Riccati
recursion uses Q=diag(8,5,120,12,120,12)*dt and R=dt. Its terminal cost is the
upright discrete algebraic Riccati solution. Gains are sampled every 0.05 s
with an additional last sample at 7.995 s and linearly interpolated in YAML.
`swingup-feedback-gains.csv` retains the sampled design. No SciPy dependency is
needed at runtime. To regenerate into a new directory with NumPy, SciPy and PyYAML:

```bash
python scripts/validation/build_double_feedback.py --output-dir /tmp/double-feedback
```

At 8 s the existing capture check and upright feedback take over. Default cart
travel is ±4 m in balance, open-loop swing-up and feedback swing-up scenes.
`rail_limit` is a marking value used by the failure guard. The fixed scene
endpoints are 160 and 600 pixels with a 55 px/m cart scale centered at 380.
Changing the limit manually also requires matching the scene's rail drawing.

The reference is retained after a disturbance. Feedback changes the applied
acceleration on every step, but does not calculate a new reference trajectory.
This is local trajectory tracking, not a global swing-up policy or nonlinear MPC.
Regression tests cover separate ±4 m/s² pushes at 1, 3, 5 and 7 s at dt=0.005
and 0.0025 s, opposing initial angle offsets of ±0.1 rad, physical equation
consistency and rail failures beyond ±4 m. The same 3 s rightward push fails
when `feedback_enabled=0`. Arbitrarily large or repeated pushes are not covered.

The feedback recording applies 4 m/s² at 3 s and 20 m/s² at 20 s, after the
sustained balance indicator is active. It runs for 32 s and ends with balance
restored. Regression tests also cover both directions of the stronger push.
