# Development and validation

Create a virtual environment and install the development dependencies:

```bash
python -m pip install -e '.[dev,viz,pygame,docs]'
```

`release/requirements-py312-linux.txt` records the tested Python 3.12/Linux
versions. To use it as constraints, add
`-c release/requirements-py312-linux.txt` to the installation command.
It is a platform-specific snapshot rather than a lockfile for every Python version.

## Run the checks

```bash
bash scripts/validation/check_release.sh
```

This runs Ruff, the complete pytest suite including slow tests, coverage with
subprocess and multiprocessing collection, all template checks, documentation
links, wheel contents, the 10,000-step trace regression and a strict site build.
The report files are `generated/coverage/coverage.json` and
`generated/coverage/html/index.html`.

For a shorter development loop:

```bash
python -m ruff check .
python -m ruff format --check .
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -m "not slow"
```

## What the tests execute

| Area | Automated checks | Boundary |
| --- | --- | --- |
| Engine | Tokens, guards, resources, reservations, stochastic outcomes, external actions, trace behavior | Coverage reports identify unexercised branches |
| Examples | Every YAML model, both headless configs, all four MC configs and the campaign | Large models use bounded step counts; MC sweeps use one repetition |
| Pygame | Every scene executes, renders, receives configured controls and resets; keyboard loop checked | SDL dummy driver; real window behavior remains a manual check |
| Tutorials | First-run commands, complete model/run/MC snippets, campaign CLI, ROS offline driver | Explanatory YAML fragments and external installation commands are not standalone programs |
| Templates | All 26 built-in templates and generated projects | Short executions, not full scientific experiments |
| Packaging | Wheel contents plus separate clean installation of built artifacts | System Graphviz and ROS are outside the base Python package |
| Website | Markdown paths, strict build, rendered links, anchors and assets | Visual and browser interaction checks remain separate |

`tests/test_examples.py` discovers example YAML files and fails if a new config
kind has no execution test. Named complete tutorial snippets are read directly
from Markdown by `tests/test_tutorials.py`, avoiding a second copy of the code.
Partial snippets describe individual fields; combine them with their stated model.

## Test a distribution in a clean environment

Build both artifacts, then install each in a different new environment:

```bash
python -m build
python scripts/validation/check_install.py dist/*.whl --output /tmp/rapn-wheel-check
python scripts/validation/check_install.py dist/*.tar.gz --output /tmp/rapn-sdist-check
```

Choose unused output directories. Each check creates a new venv, removes inherited
Python import paths, installs only base dependencies, runs `pip check`, generates
and executes a model, generates its documentation, and verifies Monte Carlo
outcomes. The imported RAPN must come from the new environment's `site-packages`.
The check downloads dependencies from the configured pip index.

## Continuous integration

`.github/workflows/ci.yml` defines the complete checks for Python 3.10, 3.12 and
3.13, clean wheel/sdist installations and a separate Docker build/run check.
The validation workflow runs on pushes and pull requests; inspect the current
[GitHub Actions results](https://github.com/mfigat/rapn-core/actions) for the
commit you are testing. The [Pages workflow](pages.md) builds automatically; publication is gated by
the owner-controlled `RAPN_PAGES_ENABLED` variable, unset/false by default.

## Remaining verification

A passing suite does not establish full statement or branch coverage. Review the
HTML coverage report before changing untested code. Areas needing further tests
include Graphviz display variants and video export, some error paths, live GUI
scheduling and the legacy timeline utility. The legacy structural reachability
helper discards timing and resource semantics; it is not a full RAPN verifier.

ROS/Nav2/Gazebo execution and numerical agreement with the RA-L tables require
separate evidence. Use the [reproduction guide](reproducibility.md) and
[manual release checklist](release-checklist.md).
