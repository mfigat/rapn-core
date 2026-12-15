# RAPN concepts

This page summarizes the concepts implemented by the package and follows the
terminology of [the RAPN article](https://doi.org/10.1109/LRA.2026.3754631),
Section II.

## State

A RAPN execution state consists of:

- a **marking** assigning real-valued state to places; and
- residual execution times for currently active timed transitions.

This lets a model represent both classical token-flow state and quantities such
as energy, distance, temperature, counters, environmental variables, or design
parameters.

## Arc and behavior mechanisms

The implementation supports the mechanisms used by the RAPN formalism:

- **normal arcs** for consuming/producing tokens;
- **read/data dependencies** through guards and model variables;
- **resource rates and limits** for continuous consumption/production while a
  transition is active;
- **inhibitor arcs** for threshold-based blocking;
- **failure outputs** for unsuccessful activation or completion;
- **guards** evaluated from the current marking;
- **action updates** for executable marking transformations.

## Timing and uncertainty

Transitions may have execution duration and stochastic parameters. The simulator
supports deterministic, random, and priority-weighted selection behavior, as
well as probabilities associated with transition activation and completion.

## Three execution phases

The manuscript defines execution in three conceptual phases:

1. **evaluate enabled/fireable transitions** - normal inputs, guards, inhibitors,
   resource limits, and reservations are checked;
2. **select and activate transitions** - compatible transitions are chosen using
   the selected policy and successful starts consume required inputs;
3. **execute/evaluate active transitions** - resources and action state evolve,
   residual time decreases, and transitions complete, fail, or are aborted.

The implementation in `src/rapn/core/timed_petri_net.py` is the executable engine
for these semantics.

## Why RAPN is aimed at architecture evaluation

The research workflow uses a common executable model to vary architectural
choices - such as power source, subsystem reliability, operational policy,
resource capacity, or number of robots - and then compares mission-level outcomes.
The software therefore treats tracing, interactive observation, and Monte Carlo
analysis as complementary views of the same RAPN model rather than separate
modeling languages.

## Distinguish unsuccessful execution paths

See [Transition outcomes](transition-outcomes.md) for the differences between
unsuccessful activation, unsuccessful completion, and inhibition of an active
transition, including a deterministic executable example and observed outputs.
