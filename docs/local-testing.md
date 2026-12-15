# Test RAPN Core on your laptop

For a repeatable checklist with logs, expected outputs and handoff criteria,
start with [quick developer and collaborator checks](developer-testing.md).

Use this guide to validate a source checkout, then follow the tutorials to
inspect the user-facing behavior. Automated checks and hands-on inspection
cover different things; the Docker runtime check is a separate step.

The commands below assume Linux, Bash, Git and Python 3.12 with `venv` support.
Python 3.12/Linux is the locally validated environment. The repository also
has CI definitions for Python 3.10 and 3.13; check their actual GitHub Actions
results. Docker must be installed and accessible for the container checks.

## 1. Download or update the source

For a new checkout:

```bash
git clone https://github.com/mfigat/rapn-core.git
cd rapn-core
```

If the repository is private, authenticate with your GitHub account or clone
with `git@github.com:mfigat/rapn-core.git` using your SSH key.

For an existing checkout, enter its `rapn-core` directory and inspect it first:

```bash
git status
git branch --show-current
git log -1 --oneline
```

When the working tree is clean, update the main branch:

```bash
git switch main
git pull --ff-only
```

Keep your own changes if Git reports a conflict. Record `git rev-parse HEAD`
with your test results. All following commands run from the repository root.

## 2. Prepare the Python environment manually

Graph rendering requires the system `dot` executable. On Debian/Ubuntu:

```bash
sudo apt install graphviz
```

Create a virtual environment and install the development, reporting,
visualization and documentation dependencies:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,viz,pygame,docs]'
python -m pip check
python -c "import rapn; print(rapn.__file__)"
```

If `.venv` already contains your Python 3.12 environment, activate it and repeat
the installation and checks. To keep an older environment intact, use a fresh
checkout with its own `.venv`. The imported module should come from this
checkout's `src/rapn`. Remove inherited `PYTHONPATH`/`PYTHONHOME` overrides if
they point to another project, and use a clean terminal for this repository.

Check the installed command interfaces:

```bash
rapn --help
rapn-init --help
rapn-doc --help
rapn-draw --help
rapn-pygame --help
rapn-mc --help
rapn-campaign --help
```

## 3. Run automated checks

Start with a short smoke check:

```bash
bash scripts/validation/smoke.sh
```

It checks imports, a headless run, Monte Carlo, campaign execution, templates,
documentation links and compact traces. It ends with `Smoke test: PASS`.
Temporary smoke outputs are removed when the command exits.

Then run the broad repository validation:

```bash
bash scripts/validation/check_release.sh
```

It runs Ruff, the complete pytest suite, coverage, all 26 packaged template
entry points, documentation checks, a wheel build/content check, the
10,000-step trace-size regression and a strict documentation-site build.
The worker-option update passed **263 tests** locally; the count can grow as
the code evolves. The final message should be `Release checks: PASS`.

Inspect these outputs:

- `generated/coverage/html/index.html`: statement and branch coverage.
- `generated/coverage/coverage.json`: machine-readable coverage.
- `site/index.html`: generated documentation.

This script renders Pygame tests using SDL's dummy driver. It does not open a
real interactive window, run Docker, or reproduce a complete research paper.
You do not need to run `pytest` separately after this check. For a shorter
iteration while developing, use:

```bash
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -m "not slow"
```

## 4. Follow the tutorials and inspect outputs

Read [your first execution](getting-started.md), then use the
[tutorial roadmap](tutorials/00-roadmap.md) in this order:

| Area | Tutorial | What to inspect |
| --- | --- | --- |
| Models and Python API | [1. Define a model](tutorials/01-model-definition.md) and [first execution](getting-started.md) | Expected final marking, generated project, model structure |
| Single simulations | [2. Headless runs](tutorials/02-headless-config.md) | State/event CSVs and HTML traces |
| Interactive visualization | [3. Pygame](tutorials/03-pygame-scene.md) | Real window, run/pause, stepping, reset and configured controls |
| Monte Carlo | [4. Monte Carlo](tutorials/04-monte-carlo.md) | Per-run outcomes, statistics, seeds and worker metadata |
| Architecture comparisons | [5. Campaigns](tutorials/05-campaigns.md) | Scenario reports and campaign summary |
| External actions | [6. Offline external actions](tutorials/06-ros2.md) | Completion, failure and timeout; no ROS installation needed |
| Resource dynamics | [Battery tutorial](tutorials/07-battery-cycle.md) | Drive/recharge phases, variable rates and modular models |
| Independent research projects | [External models and campaigns](tutorials/08-external-projects.md) | Generated project and its single-run, MC and campaign workflow |

For a quick real-window check from a graphical desktop:

```bash
rapn-pygame examples/pygame/01_robot_scene/scene.yaml
```

If you previously set `SDL_VIDEODRIVER=dummy` or `SDL_AUDIODRIVER=dummy` in your
terminal, unset those variables before this manual check. Pygame runs separately
from unattended Monte Carlo and campaigns.

You can read all documentation locally in a browser:

```bash
mkdocs serve
```

Open the printed address, normally `http://127.0.0.1:8000/`. Stop the documentation
server with Ctrl+C before using that terminal for another command.

## 5. Check wheel and source-archive installation

For a release-style check of packaging in clean environments:

```bash
python -m build
python scripts/validation/check_install.py dist/*.whl --output /tmp/rapn-wheel-check
python scripts/validation/check_install.py dist/*.tar.gz --output /tmp/rapn-sdist-check
```

Use unused output directories and select the intended artifact explicitly if
`dist/` contains multiple versions. Each command creates a new environment,
installs the artifact, checks imports and dependencies, and executes examples.
Initial package downloads require network access. See the
[development guide](development.md) for the exact coverage and remaining limits.

## 6. Check the separate Docker runtime

With Docker running and permission to access its daemon:

```bash
docker version
bash scripts/validation/check_container.sh
```

The script builds `rapn-core:local`, starts disposable containers, verifies the
unprivileged default user, checks the minimal model's final marking, and runs
six Monte Carlo executions on two workers. The expected final message is:

```text
Container check: PASS (final marking and six Monte Carlo outcomes on two workers)
```

It removes its temporary output directory. Follow the
[Docker tutorial](containers.md) to retain results on the host or mount your
own models. The runtime image contains the core and example models; it does
not include the full test suite, Pygame, HTML/plot extras or ROS/Gazebo/MuJoCo.
Run the Python checks above for those Core test and visualization features.

## 7. Interpret the result

Passing these checks provides evidence for the tested code paths, packaged
examples, documentation and runtime setup. Review coverage and manually inspect
the graphical behavior; this is not a guarantee of every possible model or
platform. Live robotics integrations are outside RAPN Core's current release.
Paper experiments have their own protocol in the
[RA-L companion tutorial](https://github.com/mfigat/rapn-ral-2026/blob/main/docs/tutorial.md).
