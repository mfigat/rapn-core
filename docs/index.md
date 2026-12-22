---
hide:
  - toc
  - navigation
---

<div class="rapn-hero" markdown="1">
<p class="rapn-eyebrow">RAPN Core / v0.2.0</p>

# Resource-Aware Petri Nets

Model robotic tasks together with their execution time, resource use and
uncertainty. RAPN provides a Python engine, a YAML model format and tools for
simulation and architecture comparison before detailed controller implementation.

<div class="rapn-callout" markdown="1">

**RAPN research in IEEE Robotics and Automation Letters (RA-L), 2026**

[Resource-Aware Petri Nets for Robotic Architecture Evaluation](https://doi.org/10.1109/LRA.2026.3754631)

Maksym Figat, Alessandro Pinto and Ryan M. Mackey. [Citation and BibTeX](citation.md).

**Related RA-L research: RSTM2**

[A Methodology for Robotic Specification Synthesis](https://ieeexplore.ieee.org/abstract/document/11802925)
presents a methodology for synthesizing robotic specifications from structured
task and system descriptions. [RSTM2 and its relationship to RAPN](related-research.md#rstm2).


</div>

[Get started](getting-started.md){ .md-button .md-button--primary }
[Try the interactive mission](tutorials/09-interactive-mission.md){ .md-button }
[Compare architectures](tutorials/10-interactive-architectures.md){ .md-button }
[Read the tutorials](tutorials/00-roadmap.md){ .md-button }
</div>

## Watch a robotic mission unfold

Sample collection, concurrent tasks and changing operating conditions, from one
rover to a team. These recordings come from the Mars Sample Return-inspired
research case study.

<div class="rapn-mission-gallery" markdown="1">
<figure markdown="1">

![1 rover, S8 Mars Sample Return simulation](assets/showcase/msr-one-rover.png){ .rapn-animation data-animation="msr-one-rover.gif" loading="eager" decoding="async" width="480" height="479" }

<figcaption><strong>1 rover, S8</strong><br>One premium rover collects samples across changing day/night conditions.</figcaption>
</figure>
<figure markdown="1">

![2 rovers, S9 Mars Sample Return simulation](assets/showcase/msr-two-rovers.png){ .rapn-animation data-animation="msr-two-rovers.gif" loading="eager" decoding="async" width="480" height="479" }

<figcaption><strong>2 rovers, S9</strong><br>Two simpler rovers execute their sampling and return tasks concurrently.</figcaption>
</figure>
<figure markdown="1">

![3 rovers, S10 Mars Sample Return simulation](assets/showcase/msr-three-rovers.png){ .rapn-animation data-animation="msr-three-rovers.gif" loading="eager" decoding="async" width="480" height="479" }

<figcaption><strong>3 rovers, S10</strong><br>Three simpler rovers share the mission. Night capability constrains progress.</figcaption>
</figure>
</div>

*Archival scenario recordings: S8 has one premium rover. S9/S10 use teams of
simpler rovers. These excerpts are not a controlled comparison of team size or
synchronized mission clocks. [What the recordings show](research-applications.md#mission-recordings).*

[Explore the case study](article-case-study.md){ .md-button .md-button--primary }
[Run the teaching rover](tutorials/03-pygame-scene.md#follow-the-sample-return-rover){ .md-button }

<div class="rapn-status" markdown="1">

RAPN Core is a standalone framework for executable models, simulations and
architecture comparisons. The distribution is named `rapn-core`; Python imports
and commands use `rapn`. Its API may change in future releases.

RAPN is available under the [MIT License](license.md).

</div>

<div class="rapn-model" markdown="1">

![A token moves from Ready through the timed Work transition to Done](assets/minimal_overview.svg)

A minimal timed model. Add resource flows, guards and stochastic outcomes as the
system requires.
</div>

<div class="grid cards rapn-paths" markdown="1">

- **Define a model**

    Describe task structure and resource constraints in YAML. Compose larger
    models from reusable subnetworks.

    [Modeling tutorial](tutorials/01-model-definition.md)

- **Inspect execution**

    Follow state changes in traces, generate model diagrams or explore an
    interactive scene.

    [Execution tutorial](tutorials/02-headless-config.md)

- **Compare architectures**

    Vary design parameters and uncertain outcomes. Compare scenarios under a
    common Monte Carlo protocol.

    [Monte Carlo tutorial](tutorials/04-monte-carlo.md)

</div>

## From execution to evidence

Watch a recorded task sequence and its energy budget, then inspect the reports
used to compare model configurations. Both workflows have runnable tutorials.

<div class="rapn-evidence-gallery" markdown="1">
<figure markdown="1">


![Recorded Drive, Collect and Return transitions with energy consumption](assets/showcase/mission-replay.png){ .rapn-animation data-animation="mission-replay.gif" loading="lazy" decoding="async" width="960" height="540" }


<figcaption>A recorded RAPN execution: task state, active transitions and energy.</figcaption>

[Replay an execution](tutorials/06-trace-animation.md)
</figure>
<figure markdown="1">


![Animated overview of real campaign and scenario report screenshots](assets/showcase/campaign-report-tour.png){ .rapn-animation data-animation="campaign-report-tour.gif" loading="lazy" decoding="async" width="960" height="600" }


<figcaption>Report screenshot tour: compare architectures, then inspect one scenario.</figcaption>

[Generate campaign reports](tutorials/05-campaigns.md#generate-a-campaign-dashboard-with-scenario-reports)
</figure>
</div>

## Advanced examples of dynamics and control

These optional examples extend the mission and resource workflows with numerical
dynamics and control. **RAPN executes the controller defined in the model.**
In the pendulum examples, it evaluates the programmed control inputs alongside
the simulated dynamics. Select **Play animation** to watch an example.

<div class="rapn-evidence-gallery" markdown="1">
<figure markdown="1">

![Cart pendulum swinging up and balancing upright](assets/tutorials/cart-balance-poster.png){ .rapn-animation data-animation="cart-balance.gif" loading="lazy" decoding="async" width="960" height="615" }

<figcaption><strong>Pendulum swing-up and balance</strong><br>RAPN executes the controller defined in the model and switches between swing-up and balance. Pygame displays the resulting state.</figcaption>

[Try the pendulum and push the cart](tutorials/03-pygame-scene.md#5-more-advanced-example-single-inverted-pendulum-supervisor)
</figure>
<figure markdown="1">

![Double cart pendulum correcting a push during swing-up and balancing upright](assets/tutorials/double-feedback-poster.png){ .rapn-animation data-animation="double-feedback.gif" loading="lazy" decoding="async" width="960" height="615" }

<figcaption><strong>Double pendulum with feedback throughout</strong><br>RAPN executes a controller that corrects deviations from a reference trajectory during swing-up, then maintains upright balance. This recording includes a push during swing-up and a push five times stronger after stabilization.</figcaption>

[Try feedback during swing-up](tutorials/03-pygame-scene.md#feedback-during-double-pendulum-swing-up)
</figure>
<figure markdown="1">

![Mass oscillating on a spring with a damper](assets/tutorials/mass-spring-poster.png){ .rapn-animation data-animation="mass-spring.gif" loading="lazy" decoding="async" width="768" height="492" }

<figcaption><strong>Mass, spring and damper</strong><br>RAPN updates position and velocity and detects when motion settles. This example simulates passive spring and damping forces.</figcaption>

[Explore the mass, spring and damper](tutorials/03-pygame-scene.md#4-main-tutorial-example-mass-spring-damper)
</figure>
</div>

The control laws and reference trajectory are explicitly supplied in the models.
RAPN executes the controllers alongside the simulated dynamics. The double
pendulum adjusts its control input from the current state at every step, while
retaining its reference trajectory. This is local trajectory tracking, not a
controller that can recover from any initial state.

## Run your first model

Install RAPN in a Python virtual environment, then execute the minimal example:

```bash
python -m pip install -e .
rapn examples/headless/01_minimal/net.yaml --steps 5 \
  --output-dir generated/first-run --save-trace --no-save-html-analysis
```

The `Work` transition moves one token from `Ready` to `Done`.
The [installation guide](installation.md) covers dependencies;
[first execution](getting-started.md) explains the output.

## The RAPN article

**Resource-Aware Petri Nets for Robotic Architecture Evaluation**  
Maksym Figat, Alessandro Pinto and Ryan M. Mackey  
*IEEE Robotics and Automation Letters*, 2026

[Read the article](https://ieeexplore.ieee.org/abstract/document/11802924){ .md-button }
[Cite RAPN](citation.md){ .md-button }

The article presents the formalism, its execution semantics and an architectural
evaluation methodology. A Mars Sample Return-inspired study compares power
sources, operating policies and rover teams across 15 scenarios.

## Research Applications and Case Studies

This release includes the engine, reusable templates and small executable examples.
The complete paper experiments and the live ROS 2/Gazebo bridge are separate
materials that are not publicly provided with this release.

- [Publications and companion materials](research-applications.md)
- [Run an independent campaign project](tutorials/08-external-projects.md)
- [Release scope and paper reproducibility](reproducibility.md)
- [External-action example without ROS](external-actions.md)
- [ROS 2 Integration and the planned rapn-ros2 package](integrations/ros2.md)
- [Related research: RSTM2 and RAPN](related-research.md)
- [Cite the formalism and software](citation.md)

## Community and Research Collaboration

**Have an interesting robotic system or research problem?**

We welcome suggestions for new RAPN examples, benchmarks and research applications.
You do not need prior experience with RAPN or Petri nets. Describe your problem,
mission objectives, resource constraints or research questions in plain language.
Selected proposals may become public executable examples, benchmarks or starting
points for scientific collaboration. Not every request will be implemented.

- [Request a RAPN example](https://github.com/mfigat/rapn-core/issues/new?template=example_request.yml)
- [Propose a research collaboration](https://github.com/mfigat/rapn-core/issues/new?template=research_collaboration.yml)
- [Suggest a Core feature](https://github.com/mfigat/rapn-core/issues/new?template=feature_request.yml)
- [Report a bug](https://github.com/mfigat/rapn-core/issues/new?template=bug_report.yml)

**GitHub issues will be public.** Do not include confidential research,
personal contact details or proprietary data. See the [community guide](community.md)
for review expectations and the planned home for community examples.
