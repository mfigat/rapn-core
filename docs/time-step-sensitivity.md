# Choosing the simulation step Δτ

`delta_t` is part of an executable RAPN model's semantics and must be reported
with experiment results. It affects when guards are evaluated and new actions
start, as well as numerical integration in action equations. A smaller value
usually costs more computation; it does not by itself establish model validity.

## A small runnable example

The repository includes a two-action chain (`examples/time_step/chain.yaml`)
and a companion script. From the repository root, after installing RAPN:

```bash
python examples/time_step/run.py
```

Each action lasts 0.15 s. The first consumes energy at 2 J/s and the second at
1 J/s. Starting from 10 J, the continuous reference finishes at 0.30 s with
9.55 J. With Δτ=0.1 s the first action completes at 0.15 s, but its successor
starts at the next activation boundary, 0.20 s, and finishes at 0.35 s. Reading
the marking after the enclosing step reports time 0.40 s. The script prints
both event completion and observation times. The energy is still 9.55 J because
these constant rates are integrated over the clipped active durations; waiting
between actions has zero net energy flow in this example.

This distinction matters for deadlines: an event time and a polling time are
different observables. A trace timestamp does not retroactively start a successor
at an earlier point inside the current simulator step.

## What converges, and against which reference?

For an isolated sequential chain with durations d₁,…,dₙ, immediate handoff in
the continuous reference, and no competing transitions or additional guards:

```text
T_exact = Σ d_i
T_event(Δτ) = Σ[i=1..n−1] ceil(d_i / Δτ) Δτ + d_n
0 ≤ T_event(Δτ) − T_exact < (n−1) Δτ
```

These equations describe the example, not a general error bound for all RAPN
nets. A deadline can turn a small timing error into a different binary outcome.
For nonlinear action equations, integration errors also matter. A left-endpoint
update `E = E + f(t)*dt` approximates an integral, while a constant resource rate
with clipped active time may reproduce its integral up to floating-point error.
Resource saturation, guard crossings, aborts and concurrency need separate tests.

Use an analytic solution or an independently validated reference where possible.
The finest tested step is a comparison point, not automatically ground truth.
Test representative workloads and boundary cases; report differences in mission
success, delivery time, energy, resource violations and computational cost. A
stable aggregate mean can hide changed individual outcomes near a threshold.

## Paper sensitivity studies

The full scenario sensitivity studies and their analytical references belong to
the separate paper experiment archive, which is not included in this release.
The small example above is runnable here. See [release scope](reproducibility.md)
for the distinction between example execution and paper-result reproduction.

## Offline analysis, online operation and long horizons

For offline studies, select the coarsest step that satisfies explicitly chosen
accuracy tolerances for the observables and decisions under study. Check at least
one finer step, and include states near energy or deadline thresholds. Report
runtime, steps, hardware and logging settings alongside accuracy.

Online execution additionally needs measurements on the target hardware, including
worst-case computation, scheduling jitter, input/output latency and deadlines.
A simulation step of 0.1 or 1 s is not a guarantee that a controller can meet its
real-time budget. Simulator time, ROS timer period, physical control frequency
and Gazebo integration step should be specified separately.

Choose resolution from the fastest relevant dynamics and events, as well as the
required error tolerance. A months-long horizon does not justify Δτ=100 s if a
critical event lasts one second. Conversely, sub-millisecond steps add little
value if model assumptions or measurements are much less precise. Adaptive or
multirate execution could be useful future work; this benchmark does not implement
or validate changing the step during a run.

Keep probabilities' units explicit. A constant hazard λ per second corresponds
to `p(Δτ)=1−exp(−λΔτ)` for one Δτ interval. A probability per completed action
has different semantics and should not be rescaled merely because the engine
step changes. The S8 mobility failure parameter belongs to completed driving
actions. Log both the number of checks and active driving time.

## PRISM and UPPAAL do not remove every approximation

PRISM can calculate exact rational results for the finite DTMC used in this
study (`-exact`). `P=? [ F "mission_success" ]` asks for a probability;
`P>=0.75 [ F "mission_success" ]` asks whether it meets a threshold. For expected
energy until mission termination, include both success and failure in the target.
A success-only reachability reward is infinite when success is not almost sure,
under [PRISM's reward semantics](https://www.prismmodelchecker.org/manual/PropertySpecification/Reward-basedProperties).
Exact arithmetic applies to the encoded abstraction, not automatically to a
continuous physical robot or the original full RAPN scenario.

UPPAAL SMC represents continuous action times and differential energy rates
without imposing RAPN's activation grid. It still has sampling uncertainty and
numerical solver settings. UPPAAL 5 uses an adaptive Runge-Kutta integrator;
see [the official options documentation](https://docs.uppaal.org/gui-reference/menu-bar/options/).
Report integration settings and measured error against a reference. A statistical
confidence interval concerns sampling uncertainty and does not bound numerical
or modeling error. SMC evidence also does not prove a universal safety property.

See also [the formalism comparison](formalism-comparison.md) and
[paper-material availability](reproducibility.md).

