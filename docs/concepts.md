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
for this workflow. Its resource-admission contract differs in the respects
described below.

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

## Resource admission in this implementation

Core stores outstanding reservation **magnitudes**: `abs(rate) × remaining_time`.
For a new constant-rate activity, consumption checks available energy above the
effective lower bound; production checks headroom below the effective upper bound.
Previously granted reservations in the same selection step also count. Reservation
changes admission bookkeeping, while actual resource marking evolves during execution.

This differs from the signed reservation sum in the article. Concurrent production
does not offset a new consumption reservation in Core. For example, with energy 5,
a production reservation of 3, and a proposed consumption of 6, the signed net
forecast is 2, whereas Core's consumption admission budget is −4 and the candidate
waits. Different activity end times can also make a net-final-balance test unsafe:
intermediate resource levels matter.

Timed admission checks the bound in the direction of the candidate rate. It does
not promise rejection solely because the initial marking violates the opposite
bound. External execution additionally checks both bounds while integrating.
Variable rates and action updates require separate analysis; an initial admission
check is not a proof of arbitrary future state safety. Regression tests in
`tests/test_resource_semantics_review.py` record these implementation/formalism
differences as strict expected failures. General equivalence is not established.
