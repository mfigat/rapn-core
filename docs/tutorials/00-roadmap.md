# Tutorials: three levels, three learning paths

Start with [first execution](../getting-started.md), then
[T4: define a model](01-model-definition.md),
[T5: inspect a headless run](02-headless-config.md) and
[T10: run a Monte Carlo study](04-monte-carlo.md).
**This is the recommended starting path.** Stop once it covers your use case.
Add [T11: campaigns](05-campaigns.md) only when comparing architectures.

The full catalog has 15 tutorials, identified by **T1-T15**. The browser labs,
Pygame scenes, battery lessons, modularity and movie rendering are optional.
The paths below are deeper alternatives, not a checklist required to use RAPN.

## See what you can build

- **A mission in motion:** [sample-return rover and robot teams (T6)](03-pygame-scene.md).
- **An explainable execution:** [battery state and transitions (T7)](07-battery-cycle.md), [recorded trace replay (T15)](06-trace-animation.md).
- **An experiment with evidence:** [Monte Carlo report tour (T10)](04-monte-carlo.md#generate-and-explore-the-graphical-monte-carlo-report), [architecture campaign tour (T11)](05-campaigns.md#generate-a-campaign-dashboard-with-scenario-reports).
- **A research application:** [archival Mars mission recordings with 1, 2 and 3 rovers](../research-applications.md#mission-recordings).

Pendulum scenes are optional advanced demonstrations of continuous dynamics and
supervisory logic. Start with missions and resource constraints to learn what
RAPN contributes. The numerical controller in a pendulum model is explicitly
programmed, not synthesized by the Petri net.

## Choose your path

| You want to... | Suggested sequence | What you will leave with |
| --- | --- | --- |
| **Understand PN and RAPN** as an interested newcomer | [T1](from-petri-nets-to-rapn.md) → [T2](09-interactive-mission.md) → [T3](10-interactive-architectures.md) | An intuition for tokens, timed actions, energy and uncertainty. The browser labs need no installation. |
| **Study RAPN in depth** as a student or researcher | [T1](from-petri-nets-to-rapn.md) → [T2](09-interactive-mission.md) → [T4](01-model-definition.md) → [T5](02-headless-config.md) → [T7](07-battery-cycle.md) → [T8](07-battery-variable-rates.md) → [T9](07-battery-resource-limits.md) → [T10](04-monte-carlo.md) → [T11](05-campaigns.md) | Executable models, resource semantics and an understanding of stochastic evaluation. Add T6 for scenes or T12 for modularity. |
| **Build and evaluate your own model** in research or industry | [T4](01-model-definition.md) → [T5](02-headless-config.md) → [T6](03-pygame-scene.md) → [T7](07-battery-cycle.md) → [T8](07-battery-variable-rates.md) → [T10](04-monte-carlo.md) → [T11](05-campaigns.md) → [T12](07-battery-modules.md) → [T13](11-shared-model.md) → [T14](08-external-projects.md) | A project exercised headlessly, in Pygame and through Monte Carlo. Campaigns organize comparisons. Add T15 for trace movies. |

## How to use a tutorial

Each tutorial starts with its **T-number**, level and a link back here. The single
Previous/Next row at the bottom follows T1-T15. The paths above are intentional
shortcuts. File names retain older numbers for stable URLs: **the page title is
the tutorial ID**, not the filename.

For terminal work, read **Before you start**, open a terminal and activate the
specified virtual environment. Commands use Bash. YAML blocks are files to save.
Expandable **See the result** sections show outputs or describe the window/files
you should obtain. Captured Pygame images show actual renderer output. Browser
labs T2-T3 need no installation unless you choose their local-execution sections.
T14 intentionally uses a separate regular installation. T15 adds optional Manim.

Before running local commands, follow [installation](../installation.md) and
[first execution](../getting-started.md). Experienced readers can skim T4-T5.
New readers should start with T1-T2. The research paper is optional background,
not a prerequisite for learning the software.

---

## Tutorial numbers and page addresses

Use **T1–T15** in page titles and navigation to follow the learning order.
Some URLs retain older filenames, such as `01-model-definition` for T4.
Those names predate this order and remain stable so existing links continue to
work. They are not a second tutorial numbering scheme.

## Introduction (Beginner): see the idea

Short conceptual explanations and browser experiments. No prior RAPN knowledge required.

| ID | Tutorial | What to look for |
| --- | --- | --- |
| T1 | [From Petri nets to RAPN](from-petri-nets-to-rapn.md) | Places, transitions, time and resources |
| T2 | [Rover mission and energy](09-interactive-mission.md) | Explain the mission, then execute it with synchronized views |
| T3 | [Compare architectures](10-interactive-architectures.md) | Why one successful run is not a reliability estimate |

---

## Explore (Intermediate): understand and use the mechanisms

Run small examples and change one assumption at a time.

| ID | Tutorial | Prerequisite / focus |
| --- | --- | --- |
| T4 | [Define a model](01-model-definition.md) | Installed Core. YAML structure and task states |
| T5 | [Run a headless model](02-headless-config.md) | T4. Traces and reports |
| T6 | [Connect a Pygame scene](03-pygame-scene.md) | T4-T5, Pygame and a display. Bind model state to a scene |
| T7 | [Drive and recharge](07-battery-cycle.md) | T4-T5. The basic battery cycle |
| T8 | [Variable energy rates](07-battery-variable-rates.md) | T7. Consumption and charging laws |
| T9 | [Resource limits and admission](07-battery-resource-limits.md) | T7-T8. Thresholds, bounds and reservations |
| T10 | [Monte Carlo experiments](04-monte-carlo.md) | T4-T5. Repetitions, parameters and outcomes |
| T11 | [Compare architecture campaigns](05-campaigns.md) | T10. Consistent multi-scenario comparisons |

---

## Build (Expert): assemble your own study

Combine the mechanisms in a larger, reusable project. Expert describes the integration
scope. It does not mean you need to know RAPN internals.

| ID | Tutorial | Prerequisite / deliverable |
| --- | --- | --- |
| T12 | [Build a modular model](07-battery-modules.md) | T8. Split the battery example into reusable files |
| T13 | [One model, three workflows](11-shared-model.md) | T5, T6, T10-T11. Share one task graph across clients |
| T14 | [Your own model and study](08-external-projects.md) | T4-T5, T10-T11. An independent model, MC and campaign project |
| T15 | [Replay recorded executions](06-trace-animation.md) | T5 and optional Manim. A movie of an exact recorded run |

The three execution workflows are **headless**, **interactive Pygame** and
**Monte Carlo**. Campaigns coordinate Monte Carlo experiments. Trace replay
visualizes an existing result. Use [external actions](../external-actions.md)
for callbacks and [reproducibility](../reproducibility.md) for the scope of paper experiments.

Tutorial text: Copyright (c) 2026 Maksym Figat, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Code snippets and YAML models remain under the MIT License.
See [license scope and attribution](../license.md#tutorial-text-cc-by-40).
