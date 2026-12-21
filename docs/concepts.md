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

## Resource Reservation Semantics

RAPN Core v0.2.0 retains the resource reservation mechanism used in the original
experimental implementation associated with the
[IEEE RA-L article, *Resource-Aware Petri Nets for Robotic Architecture Evaluation*](https://doi.org/10.1109/LRA.2026.3754631)
(historical engine revision `cb72be01df1d3ed1be0496185b4e8b28f7207e77`).
While the article defines reservations using signed resource-change rates and
two-sided resource validity checks, the current implementation accumulates their absolute magnitudes and applies
direction-dependent resource admission checks.

This implementation provides a more conservative admission mechanism in certain
cases, potentially restricting otherwise feasible concurrent executions involving
resource production and consumption.

The existing mechanism is retained to preserve compatibility with the historical
experimental implementation. A
[reproducibility check covering five representative historical executions](reproducibility.md#representative-historical-replay)
confirmed exact agreement between the original engine and RAPN Core, with no
resource integration errors observed in these cases. Wall-clock time was excluded
from the comparison.

Alternative reservation strategies and their implications for resource safety,
execution feasibility, concurrency, and robustness under uncertainty remain
subjects of future investigation.

These checks do not establish complete semantic equivalence, universal
resource-safety guarantees, or full reproduction of all 58,000 experiments.

## Resource admission in this implementation

Core stores outstanding reservation **magnitudes**: `abs(rate) × remaining_time`.
For resource `r`, the outstanding budget is
`B[r] = sum(abs(rate[i,r]) * remaining_time[i])` over active executions. A candidate
with duration `d` adds `abs(rate[r]) * d`. Consumption checks
`marking[r] - B[r] - abs(rate[r]) * d` against the effective lower bound;
production checks `marking[r] + B[r] + abs(rate[r]) * d` against the effective
upper bound, with the implementation's floating-point tolerance.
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

Conservative reservation bookkeeping does not establish a general safety theorem.
Timed checks are directional, limits can differ between transitions, and direct
action updates or output arcs are not covered by a blanket resource invariant.
Runtime resource checks can interrupt an execution and record `_resource_error`;
a zero error count in selected runs is not proof of safety for arbitrary models.
See [the reproduction scope](reproducibility.md#representative-historical-replay).
