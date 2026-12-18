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

[Get started](getting-started.md){ .md-button .md-button--primary }
[Try the interactive mission](tutorials/09-interactive-mission.md){ .md-button }
[Compare architectures](tutorials/10-interactive-architectures.md){ .md-button }
[Read the tutorials](tutorials/00-roadmap.md){ .md-button }
</div>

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

## See a complete simulation

Follow a robot battery through driving and charging, then compare two charging
rates. The example includes the executable model, recorded data and a script
that regenerates the figures.

![Battery energy during driving and charging](assets/battery/battery-cycle.png)

[Run the battery example](tutorials/07-battery-cycle.md){ .md-button }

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
