# Guided tutorials

Start without installation: [Interactive mission](09-interactive-mission.md) or
[Architecture lab](10-interactive-architectures.md). Both replay real Core results
and include downloadable models.

Start with [installation](../installation.md) and [your first execution](../getting-started.md).
Then work through the topics relevant to your model. Commands assume the repository
root and an active environment unless a step explicitly changes directory.

For a visual introduction, follow the [battery tutorial](07-battery-cycle.md).
It includes a phase diagram, two simulation configurations and reproducible plots.

| Tutorial | What you will build or inspect | Prerequisites |
| --- | --- | --- |
| [1. Define a model](01-model-definition.md) | Tokens, timed transitions, resources and failure paths | Core installation |
| [2. Configure a headless run](02-headless-config.md) | Execution traces and optional HTML reports | Tutorial 1; `viz` for HTML reports |
| [3. Connect an interactive scene](03-pygame-scene.md) | A robot scene and mass–spring–damper model | `pygame` extra and graphical display |
| [4. Run Monte Carlo](04-monte-carlo.md) | Parameter sampling, outcomes and statistics | Core installation; `viz` for plots |
| [5. Compare architectures](05-campaigns.md) | A multi-scenario campaign | Tutorial 4 |
| [6. Replay a recorded execution](06-trace-animation.md) | Mission and battery MP4 from saved JSON | Optional `manim` extra and system Graphviz |
| [External models and campaigns](08-external-projects.md) | Create an independent project, execute a single run, Monte Carlo and a campaign, inspect results | Core installation; optional `viz` |

For middleware-independent execution callbacks, see [External actions](../external-actions.md).
The separate [ROS 2 Integration](../integrations/ros2.md) page explains the research
demonstration and planned `rapn-ros2` package.

Each reference-style tutorial explains the configuration fields as well as a
runnable example. Use the small examples before scaling to the
[paper reproducibility requirements](../reproducibility.md). Changing a model's resolution,
stopping rule or seed changes the experimental protocol and must be recorded.

## Watch → run → change → compare

Start with [From Petri nets to RAPN](from-petri-nets-to-rapn.md), run the associated YAML,
change one parameter, and compare the recorded states. Continue with
[one graph across three workflows](11-shared-model.md),
[charging limits](07-battery-resource-limits.md), and [campaign reports](05-campaigns.md).
