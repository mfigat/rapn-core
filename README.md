# RAPN Core: Resource-Aware Petri Nets

Executable models of robotic tasks, resources and uncertainty.

RAPN Core (`rapn-core`) is a Python framework that combines Petri-net task structure with timed actions,
real-valued state, resource flows, guards, inhibitors and stochastic outcomes.
It provides headless simulation, interactive Pygame scenes and Monte Carlo analysis.

Version **0.2.0** provides a standalone, general-purpose implementation of RAPN.
The Python import namespace and CLI remain `rapn`. Its API may change in future releases.

- [Documentation source and local preview](docs/installation.md)
- [Get started](docs/getting-started.md)
- [Tutorials](docs/tutorials/00-roadmap.md)
- [Quick developer and collaborator checks](docs/developer-testing.md)
- [Test the checkout on your laptop and in Docker](docs/local-testing.md)
- [Model reference](docs/model-format.md)
- [Research Applications and Case Studies](docs/research-applications.md)
- [External models and campaigns, step by step](docs/tutorials/08-external-projects.md)

To test both repositories on another computer, follow the companion's
[source-checkout installation tutorial](https://github.com/mfigat/rapn-ral-2026/blob/main/docs/tutorial.md).
It uses Python 3.12 and records the exact core commit, without requiring a
release tag. Access follows each repository's existing GitHub permissions.

## Start in a few commands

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
shows how to inspect the result and generate your own project.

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

## Research Applications and Case Studies

M. Figat, A. Pinto, and R. M. Mackey, “Resource-Aware Petri Nets for Robotic
Architecture Evaluation,” *IEEE Robotics and Automation Letters*, 2026,
doi: [10.1109/LRA.2026.3754631](https://doi.org/10.1109/LRA.2026.3754631).

[IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/11802924)
and [BibTeX](CITATION.bib). The paper introduces the formalism and a
question-driven method for evaluating robotic architectures before controller
implementation, using resource-aware models, stochastic simulation and Monte Carlo
comparisons. See [research applications](docs/research-applications.md) for the case study.

## Release scope

This repository includes the RAPN library, examples, tutorials and tests.
Installation and the documented core workflows require no private repositories.
The [external-action tutorial](docs/tutorials/06-ros2.md) also runs without ROS.

| Repository | Role | Availability |
| --- | --- | --- |
| `rapn-core` | General framework, examples, tutorials and tests | This repository |
| `rapn-research` | Ongoing research, prototypes and unpublished work | Private; not required by the core |
| [rapn-ral-2026](https://github.com/mfigat/rapn-ral-2026) | RA-L mission models, campaigns and reproduction materials | Source checkout for testing; archival release pending |

ROS 2, Gazebo and MuJoCo integrations are outside this release. Pygame is the
optional interactive frontend. See [paper reproducibility and availability](docs/reproducibility.md).

## Create an independent campaign project

After installing this checkout, run from its root:

```bash
python scripts/models/create_campaign_project.py ../my-rapn-study
cd ../my-rapn-study
rapn --config run.yaml
rapn-mc --config mc.yaml
rapn-campaign --config campaign.yaml
```

The generator copies the existing architecture-comparison example into a new
directory, including configurations, model documentation and a step-by-step README.
It refuses to overwrite an existing path. The [external-project tutorial](docs/tutorials/08-external-projects.md)
explains installation, result interpretation and optional plots.

## Docker

An optional [Dockerfile](Dockerfile) packages headless execution and Monte Carlo
analysis. See [container usage and validation status](docs/containers.md).

## Documentation website

The entire site is generated from `docs/*.md` using MkDocs Material.

```bash
python -m pip install -e '.[docs]'
mkdocs serve
# Or generate static HTML in site/:
mkdocs build --strict
```

Open the local address printed by MkDocs. A manual GitHub Pages workflow is
provided; it only deploys when explicitly dispatched. [Publishing instructions](docs/release.md)
also cover GitHub and Zenodo metadata. No deployment is needed for local use.

## Development

```bash
python -m pip install -e '.[dev,viz,pygame,docs]'
bash scripts/validation/check_release.sh
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and [the development guide](docs/development.md).
Models contain executable expressions and must come from a trusted source;
see [SECURITY.md](SECURITY.md).

## Citation and credits

RAPN creator, lead developer and maintainer: **Maksym Figat**. Associated paper
authors: **Maksym Figat, Alessandro Pinto and Ryan M. Mackey**.
See [AUTHORS.md](AUTHORS.md).

Please cite the [RA-L article](https://doi.org/10.1109/LRA.2026.3754631) when
using the formalism. [CITATION.cff](CITATION.cff) supplies GitHub's preferred
article citation; [CITATION.bib](CITATION.bib) is ready to copy into your paper.
Also record the software version used. See [the citation guide](docs/citation.md).

## License

RAPN Core is distributed under the [MIT License](LICENSE), which permits research and
commercial use, modification and redistribution with the required copyright and
license notices. Citation of the article is appreciated and is not a condition
of the license. See [the release guide](docs/release.md) for archiving.
