# RAPN, continuous and hybrid Petri nets

RAPN provides an executable modeling workflow for task logic, timed actions,
resources, outcomes and architecture-level measurements. Continuous and hybrid
Petri nets already describe important parts of this problem. The useful
comparison is therefore the semantics and encoding of a particular model,
not a claim that only RAPN can combine discrete behavior and real-valued state.

This page uses packaged templates to explain modeling choices. It makes no
numerical performance or tool-equivalence claims based on unavailable experiments.

## What is being compared?

- **Continuous PN baseline:** nonnegative real markings and specified transition
  flow rates, producing resource trajectories. The examples below use timed
  continuous dynamics; other continuous PN classes have different semantics.
- **Hybrid PN baseline:** discrete places/transitions coupled to continuous
  resource dynamics. Timed or stochastic switching must be specified explicitly.
- **RAPN:** executable timed actions, marking updates, resource rates/limits,
  admission and reservation, guards/inhibition, probabilistic outcomes and
  trace/Monte Carlo reporting. See [concepts](concepts.md) and
  [model format](model-format.md) for the actual supported syntax.

Capabilities vary between PN subclasses and tools. Explicitly encoding a
mechanism is different from having it built into the executor. Neither implies
a general expressiveness, verification or runtime advantage.

## Compare features through the templates

The [template catalog](templates.md) lists executable examples for these rows.
The matrix describes the selected baselines, not every PN extension.

| Feature | RAPN example/mechanism | Continuous PN baseline | Hybrid PN baseline |
|---|---|---|---|
| Discrete task completion | `01_basics/01_minimal`; transition lifecycle | Fluid amount abstracts individual task identity | Discrete places and transitions |
| Real-valued resources | `01_basics/04_resources`; `resource_rates`/`resource_limits` | Places and continuous flow | Continuous places with mode-dependent flow |
| Action duration | Timed active transition, remaining duration | Evolution under a rate; no individual timed job in the resource projection | Explicit timed switching or selected timed extension |
| Priority/conflicts | `01_basics/02_priority`; selection policy | Flow/conflict rule of the chosen class | Explicit scheduling or supported priority extension |
| Inhibition and abort | `01_basics/03_inhibitor`, `02_features/02_action_inhibited` | Requires a defined extended class | Guards/inhibitors and explicit abort handling, where supported |
| Resource reservation | `05_advanced/05_msr_resource_reservation`; executor admission/bookkeeping | A resource-only ODE omits commitments | Can encode commitments and admission with extra state/guards |
| Probabilistic outcomes | `01_basics/05_transition_failure`; outcome probabilities/arcs | Deterministic fluid flow is not a Bernoulli event | Stochastic/discrete extension and explicit outcome routing |
| Action equations/data | `02_features/01_actions_basic_dynamics`, `05_actions_math_functions` | Rate equations where representable | Coupled continuous equations and discrete updates |
| Concurrent instances | `02_features/03_transition_instances` | Aggregate flow has different instance meaning | Instance state/tokens and concurrency rules |
| Subnetworks/multiple robots | `02_features/multi_instance`, advanced charging examples | Tool/class dependent hierarchy/composition | Tool/class dependent hierarchy/composition |
| Error propagation | Outcome/error handling in the executable model | No direct counterpart in the resource-only projection | Explicit fault states and routing in the selected extension |
| Analysis | Execution, traces, Monte Carlo and specified observables | Simulation and class-dependent structural/analytical methods | Simulation and subclass-dependent verification |

The comparison does not demonstrate that every RAPN extension was exercised by
the paper experiments. In particular, a successful energy benchmark does not
validate data/error arcs or all concurrency/abort interactions.

## Example 1: two jobs consuming energy

Run the packaged template from a RAPN source checkout:

```bash
rapn src/rapn/templates/01_basics/04_resources.yaml --steps 20 --no-save-trace
```

It starts with two jobs and 10 units of energy. Each Work action lasts two
seconds and consumes energy at 2 units/s. Sequential execution completes at
four seconds with two Done tokens and two units of energy. For this example
we interpret the resource as joules.

### Continuous projection

Use places Battery and Spent, initially (10,0), and a flow of 2 from Battery to
Spent. Over the comparison interval 0 ≤ t ≤ 4:

```text
dBattery/dt = -2
dSpent/dt   =  2
Battery(t)  = 10 - 2t
Battery + Spent = 10
```

This reproduces energy, but not the identity or completion event of each job.
A marking of 1.5 in a fluid Delivered place is neither 1.5 discrete samples nor
a probability of delivering a particular sample.

### Hybrid encoding

Discrete FirstActive and SecondActive modes enable the drain. Deterministic
transitions switch modes after two seconds and count completed jobs. The
continuous battery evolves at −2 J/s while a mode is active. This retains the
discrete task events and resource trajectory.

## Reservation is a semantic choice that must be aligned

Use `05_advanced/05_msr_resource_reservation` to study admission with outstanding
resource commitments. In RAPN, an action can be prevented from starting because
its required resource is already committed elsewhere. Its actual state and
remaining durations matter; simply checking `energy > 0` is not equivalent.

An HPN can represent reservation explicitly with places, variables and guards.
Reservation semantics must be aligned before comparing results: an admission
check, a remaining-work reservation and an active resource limit are different
contracts. The core tests cover active resource limits and external action
lifecycles. No general equivalence between the formalisms is claimed here.

## Independent analysis tools

Statistical model checking is an analysis method. PRISM and UPPAAL have their own
model languages and semantics; this release supplies no automatic translation
from RAPN. Properties proved for an independently encoded abstraction do not
by themselves establish those properties for a full RAPN model.

Further reading:

- Ghomri and Alla, [Modeling and Analysis using Hybrid Petri Nets](https://arxiv.org/abs/0706.1716).
- David and Alla, [Discrete, Continuous, and Hybrid Petri Nets](https://doi.org/10.1007/978-3-642-10669-9).
- [PRISM SMC documentation](https://www.prismmodelchecker.org/manual/RunningPRISM/StatisticalModelChecking).
- [UPPAAL query semantics](https://docs.uppaal.org/language-reference/query-semantics/smc_queries/).

## Executor step and numerical sensitivity

See [Choosing the simulation step](time-step-sensitivity.md) for a runnable
two-action example, activation and observation timing, offline/online tradeoffs,
and numerical validation against a reference.
