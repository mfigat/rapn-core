# RAPN Core: Resource-Aware Petri Nets

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25775668.svg)](https://doi.org/10.5281/zenodo.25775668)
[![Version 0.2.0](https://img.shields.io/badge/version-0.2.0-blue)](CHANGELOG.md)
[![MIT license](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)
[![Validate](https://github.com/mfigat/rapn-core/actions/workflows/ci.yml/badge.svg)](https://github.com/mfigat/rapn-core/actions/workflows/ci.yml)
[![IEEE RA-L paper](https://img.shields.io/badge/IEEE_RA--L-paper-00629B)](https://doi.org/10.1109/LRA.2026.3754631)

A Python framework for **resource-aware Petri nets**, executable robotic tasks,
stochastic simulation and architecture evaluation. Combine timed actions,
real-valued resources and uncertain outcomes; run models headlessly, inspect
Pygame scenes or compare architectures with Monte Carlo campaigns.

[**Documentation**](https://mfigat.github.io/rapn-core/) |
[Quick Start](https://mfigat.github.io/rapn-core/getting-started/) |
[Tutorials](https://mfigat.github.io/rapn-core/tutorials/00-roadmap/) |
[Interactive Demo](https://mfigat.github.io/rapn-core/tutorials/09-interactive-mission/) |
[Research Paper](https://doi.org/10.1109/LRA.2026.3754631) |
[Citation](https://mfigat.github.io/rapn-core/citation/) |
[Related Research](https://mfigat.github.io/rapn-core/related-research/)

![A minimal executable RAPN model with task and resource places](docs/assets/minimal_overview.svg)

**Release candidate: 0.2.0.** The import namespace and CLI are `rapn`.
The API may change in future releases. The workflow badge describes the remote branch. Local uncommitted changes require
their own validation and are not covered by that badge.

## Start in a few commands

Use only trusted model files: YAML expressions, includes, actions, and scene expressions
can execute code. See [security](SECURITY.md).

From this checkout, using Python 3.10 or newer:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
rapn examples/headless/01_minimal/net.yaml --steps 5 \
  --output-dir generated/first-run --save-trace --no-save-html-analysis
```

The `Work` transition moves the token from `Ready` to `Done`. CSV traces are
written below `generated/first-run/`. The [first-run tutorial](docs/getting-started.md)
shows how to inspect the result and generate your own project. Then follow
the short [model → execution → Monte Carlo path](docs/tutorials/00-roadmap.md);
the remaining tutorials are optional.

For a resource-budget check, run:

```bash
python examples/headless/03_resource_accounting/check_budget.py --output-dir generated/budget-check
```

Expected: 117 cases agree with the analytical budget. Choose a new output directory
for each run. Then try [one task graph across three workflows](examples/sample_return/README.md).
If you installed a wheel outside this checkout, generate a project with
`rapn-init --template 01_basics/01_minimal my-project`; packaged templates do not
require a neighboring source checkout.

## What you can do

| Task | Command | Guide |
| --- | --- | --- |
| Execute and trace a model | `rapn` | [Headless runs](docs/tutorials/02-headless-config.md) |
| Create a model from a template | `rapn-init` | [Modeling](docs/tutorials/01-model-definition.md) |
| Draw a network | `rapn-draw` | [Visualization](docs/visualization.md) |
| Inspect a model interactively | `rapn-pygame` | [Pygame tutorial](docs/tutorials/03-pygame-scene.md) |
| Sample uncertain parameters | `rapn-mc` | [Monte Carlo tutorial](docs/tutorials/04-monte-carlo.md) |
| Compare multiple architectures | `rapn-campaign` | [Campaign tutorial](docs/tutorials/05-campaigns.md) |
| Generate a model reference | `rapn-doc` | [Model documentation](docs/model-documentation.md) |

Optional dependencies are separate: `.[viz]` for plots, `.[pygame]` for interactive
scenes, `.[docs]` for the website, and `.[dev]` for development. Graphviz rendering
also needs the system `dot` executable. See [installation](docs/installation.md).

## Replay an exact recorded run

![Mission trace replay with energy and execution state](docs/assets/replay/mission.png)

Follow the [self-contained mission tutorial](docs/tutorials/06-trace-animation.md)
to generate full JSON and an MP4 with `rapn-animate`. Replay never simulates again.
Manim is optional and separate from `all`; normal Core use does not require it.

| Choose | When you need |
| --- | --- |
| `rapn-draw` | Annotated static network snapshots |
| `rapn-draw --video` | Diagnostic frames from a new simulation |
| `rapn-animate` | Replay of one selected JSON trace |
| `rapn-pygame` | Interactive environment/system scenes |

## Research Applications and Case Studies

M. Figat, A. Pinto, and R. M. Mackey, “Resource-Aware Petri Nets for Robotic
Architecture Evaluation,” *IEEE Robotics and Automation Letters*, 2026,
doi: [10.1109/LRA.2026.3754631](https://doi.org/10.1109/LRA.2026.3754631).

[IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11802924)
and [BibTeX](CITATION.bib). The paper introduces the formalism and a
question-driven method for evaluating robotic architectures before controller
implementation, using resource-aware models, stochastic simulation and Monte Carlo
comparisons. See [research applications](docs/research-applications.md) for the case study.

## Related research

The related [RSTM2 methodology](https://doi.org/10.1109/LRA.2026.3754636) addresses knowledge-driven robotic specification
synthesis, while RAPN focuses on resource-aware executable models and quantitative
architecture evaluation. The methods are complementary; RAPN Core does not require
RSTM2 or provide an integrated RSTM2-to-RAPN workflow.

M. Figat, R. M. Mackey, and M. D. Ingham,
*[A Methodology for Robotic Specification Synthesis](https://doi.org/10.1109/LRA.2026.3754636)*,
IEEE Robotics and Automation Letters, 12(1), 646-653, January 2027.
[DOI: 10.1109/LRA.2026.3754636](https://doi.org/10.1109/LRA.2026.3754636). [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11802925).
An [earlier preprint](https://arxiv.org/abs/2602.05456) uses a different title.
See [related research](docs/related-research.md) for publication details.

<details markdown="1">
<summary>Research context and RAPN software</summary>

![RSTM2 and RAPN are complementary methods; only RAPN connects to Core, the companion and planned ROS 2 integration](docs/assets/research-context.svg)

</details>

## Release scope

This repository includes the RAPN library, examples, tutorials and tests.
Installation and the documented core workflows require no private repositories.
The [external-action tutorial](docs/external-actions.md) also runs without ROS.

| Repository | Role | Availability |
| --- | --- | --- |
| `rapn-core` | General framework, examples, tutorials and tests | This repository |
| [rapn-ral-2026](https://github.com/mfigat/rapn-ral-2026) | RA-L mission models, campaigns and reproduction materials | Source checkout for testing; archival release pending |

RAPN Core requires no ROS 2, Nav2 or Gazebo. Their integration was demonstrated
in the RA-L research and is intended for a separate **`rapn-ros2`** package,
which is not yet publicly available. See [ROS 2 Integration](docs/integrations/ros2.md).
Pygame is the optional interactive frontend; MuJoCo is outside this release.
See [paper reproducibility and availability](docs/reproducibility.md).
Core has documented [resource-admission differences from the article](docs/concepts.md#resource-admission-in-this-implementation);
the tests do not establish general equivalence with the formalism.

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
personal contact details or proprietary data. See the [community guide](docs/community.md)
for review expectations and the planned home for community examples.

## Documentation and development

Build and browse the [documentation locally](docs/pages.md#build-and-preview-locally),
follow the [developer checks](docs/developer-testing.md), or create an
[independent campaign project](docs/tutorials/08-external-projects.md).
[Docker instructions](docs/containers.md) cover the optional headless image.
The prepared Pages workflow requires owner enablement before deployment.

```bash
python -m pip install -e '.[dev,viz,pygame,docs]' -r requirements-validation.txt
python scripts/validation/check_metadata.py
bash scripts/validation/check_release.sh
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Models contain executable expressions
and actions and must come from a trusted source; RAPN is not a sandbox.
See [SECURITY.md](SECURITY.md).

## Citation and credits

RAPN creator, lead developer and maintainer: **Maksym Figat**. Associated paper
authors: **Maksym Figat, Alessandro Pinto and Ryan M. Mackey**.
See [AUTHORS.md](AUTHORS.md).

Please cite the [RA-L article](https://doi.org/10.1109/LRA.2026.3754631) when
using the formalism. [CITATION.cff](CITATION.cff) supplies GitHub's preferred
article citation; [CITATION.bib](CITATION.bib) is ready to copy into your paper.
Also record the software version used. See [the citation guide](docs/citation.md).

## License

RAPN Core source code, executable examples, YAML models and code snippets use the
[MIT License](LICENSE), including code shown in tutorials. Tutorial prose in
`docs/tutorials/*.md` uses
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), which requires attribution
and an indication of changes when reused or adapted. Other documentation retains
MIT unless stated otherwise. See [license scope and attribution](docs/license.md)
for details and exceptions.

Citation of the article is appreciated and is not a condition of the software
license. See [the release guide](docs/release.md) for archiving.

## Inspect and reproduce a resource-aware mission

The [interactive mission tutorial](docs/tutorials/09-interactive-mission.md)
explains why collection can succeed while return remains blocked. The
[architecture tutorial](docs/tutorials/10-interactive-architectures.md) compares
recorded stochastic outcomes. Both run as static pages; new simulations run locally.

For an independent numerical check after installation:

```bash
python examples/headless/03_resource_accounting/check_budget.py
```

Expected: 117 analytical budget matches and zero resource errors. See the
[example assumptions and outputs](examples/headless/03_resource_accounting/README.md).
