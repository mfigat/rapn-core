# RAPN for architecture evaluation

RAPN was introduced in [Resource-Aware Petri Nets for Robotic Architecture
Evaluation](https://doi.org/10.1109/LRA.2026.3754631), by Maksym Figat,
Alessandro Pinto and Ryan M. Mackey, *IEEE Robotics and Automation Letters*,
2026. [Citation and BibTeX](citation.md) are available for reuse.

## The architectural question comes first

Early robotic-system design often precedes a detailed controller or complete
subsystem implementation. RAPN models task progression together with resource
constraints, capabilities, environmental assumptions and failures. Executing
alternative models provides quantitative evidence for design decisions.

The paper's methodology starts with a mission question: for example, how does
night-operation capability change completion time and energy demand? Define the
mission criteria, choose the alternatives and varying parameters, inspect model
execution, then compare repeated runs. Use the resulting traces and metrics to
revise the design assumptions. Section III and Figure 2 describe this process.

## Three contributions

1. An executable Petri-net formalism combining timed and stochastic transitions,
   action updates, bounded resource flows with reservation, and failure handling.
2. A methodology for comparing architectural alternatives using execution,
   interactive simulation and Monte Carlo analysis against mission criteria.
3. An MSR-inspired study of five architectural questions across 15 scenarios,
   with selected ROS 2/Gazebo comparisons and an independent mathematical
   reference for one scenario.

## From the paper to the software

| Paper concept | Implementation or guide |
| --- | --- |
| Marking and residual execution time | [Concepts](concepts.md) and [model definition](tutorials/01-model-definition.md) |
| Enabled/fireable evaluation, selection/activation, execution/evaluation | `src/rapn/core/timed_petri_net.py` |
| Resource bounds and reservations | `resource_rates`, `resource_limits` and [transition outcomes](transition-outcomes.md) |
| Execution traces | [Headless tutorial](tutorials/02-headless-config.md) |
| Interactive interpretation of model state | [Pygame tutorial](tutorials/03-pygame-scene.md) |
| Repeated execution and architectural comparison | [Monte Carlo](tutorials/04-monte-carlo.md) and [campaigns](tutorials/05-campaigns.md) |
| Middleware integration | [ROS 2 Integration](integrations/ros2.md); separate package planned |

The paper denotes priority-weighted selection as `prob`; the YAML setting is
`selection_policy: priority_prob`. Read/data dependencies are expressed through
marking variables, guards and action expressions. The external-action example
is an integration interface; it requires observed action completion in place of
the ordinary timed completion rule.

## Related research: RS(TM)²

RS(TM)² (Robotic System Task to Model Transformation Methodology) combines a
structured conceptual model with resource-aware stochastic timed Petri nets
for robotic specification synthesis at mission, system and subsystem levels.
It is a related approach to executable modeling of robotic systems.

M. Figat, R. M. Mackey, and M. D. Ingham,
“[A Methodology for Robotic Specification Synthesis](https://ieeexplore.ieee.org/abstract/document/11802925),”
*IEEE Robotics and Automation Letters*, vol. 12, no. 1, pp. 646–653,
January 2027, doi: [10.1109/LRA.2026.3754636](https://doi.org/10.1109/LRA.2026.3754636).

The article does not identify its Petri-net formalism as RAPN. This reference
provides research context; this repository does not reproduce the RS(TM)²
experiments. The [RAPN article](citation.md) remains the reference for this
repository's formalism.
See [related research](related-research.md) for the open preprint, publication
metadata and a diagram of the RAPN software repositories.

## Interpreting results

RAPN supports mission-level architectural evaluation. Its conclusions depend on
the modeled assumptions, parameter ranges, stopping rules and execution step.
The paper's case-study parameters are illustrative and uncalibrated. Selected
Gazebo executions corroborate architectural trends; they do not estimate success
probabilities across the full Monte Carlo design space.

See the [case study](article-case-study.md) and [reproduction guide](reproducibility.md)
for the experiment organization and evidence required to reproduce the results.
