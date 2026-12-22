# Developer tutorial: quickly check RAPN Core

Use this checklist after a pull, before handing a branch to a collaborator, or
when checking a new laptop. Run the commands in order, from the repository root,
in the same terminal. Stop and investigate a nonzero exit status or failed
assertion before continuing.

**Daily check:** sections 1-4. **Before a handoff:** also run section 5.
**Desktop/container support:** add sections 6-7 and record any skipped checks.
No short check proves every possible model correct; the table below states what
each check covers. The longer [laptop guide](local-testing.md) explains the
individual learning tutorials.

## Check CI before pushing

Run this from the repository root with a Python environment containing PyYAML
(the normal RAPN installation includes it):

```bash
python scripts/validation/check_ci.py
```

This requires Docker with an accessible running daemon, Git, Bash, internet
access and space for the Python/Node images and isolated environments. The runner
requires at least 10 GiB free in the evidence filesystem at startup (2 GiB in
native mode) and stops before another job if less than 1 GiB remains. Docker's
own storage also needs enough space. These thresholds are a guard, not a bound
on total disk use. Pip downloads are not cached by the runner. It reads
the Python matrix and Node version from the workflows, then runs the shared
Python job for every matrix version, the documentation job and the application
container check. The same Python and documentation job scripts run on GitHub.
Images are built locally and never pushed. No deployment is performed.

The runner copies the current contents of Git-tracked files, including uncommitted
edits and staged new files, into a separate directory. It does not modify the
checkout. **Stage new release files with `git add` first.** Untracked files stop
the check to prevent a false success that depends on files absent from a clone.
For a private note that deliberately stays outside Git, use an exact exclusion:

```bash
python scripts/validation/check_ci.py --exclude-untracked lista_uwag.txt
```

Each run prints its evidence directory, containing `source.json` with the commit,
working-tree state and file hashes, per-job logs and `summary.json`. Use
`--output /path/to/new-directory` to retain evidence in a chosen location.
Failures name the log to inspect. Exit status **0** means all local jobs passed,
**1** means a failure or unavailable prerequisite, and **2** means incomplete
coverage. Long-running commands write progress to their job log.

Without Docker, a partial check is available:

```bash
python scripts/validation/check_ci.py --native
```

This creates a fresh environment for the current Python, runs the shared Python
job and, when the workflow's Node major version is installed, the documentation
job. It always reports `INCOMPLETE` after successful checks because the remaining
Python versions and application container were not checked. Native mode requires
Linux/Bash, Python venv support and the system `dot` command.

A local PASS is evidence for this file snapshot, not a guarantee of GitHub
availability or future dependency resolution. Local images use Debian Linux,
whereas hosted CI uses Ubuntu. GitHub permissions, action setup, Pages deployment
and the manually dispatched optional Manim workflow are outside this check.
After editing files, run the check again. Keep the remote CI result as the final
confirmation for the pushed commit.

## 1. Prepare the checkout and environment

These commands target Linux/Bash with Git and Python 3.12 plus `venv` support.
Use a terminal dedicated to this repository. For a first checkout:

```bash
git clone https://github.com/mfigat/rapn-core.git
cd rapn-core
```

For an existing checkout, enter its root and activate its environment; do not
clone again or switch away from the branch you intend to test. If GitHub requires
authentication, use your authorized account or the SSH clone URL
`git@github.com:mfigat/rapn-core.git`.

Install the system Graphviz executable on Debian/Ubuntu:

```bash
sudo apt install graphviz
```

Create `.venv` once, then activate it and install the optional features used by
the checks. Reuse an existing environment only if it belongs to this checkout.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev,viz,pygame,docs]'
python -m pip check
python -c "import sys, rapn; print(sys.executable); print(rapn.__file__)"
dot -V
```

`rapn.__file__` should point into this checkout's `src/rapn`. Start a clean shell
or remove inherited `PYTHONPATH`/`PYTHONHOME` overrides if it points elsewhere.

## 2. Create a fresh evidence directory

Repeat this block for each new validation attempt. Keep the printed path; it
contains logs and outputs and is ignored by Git. It does not replace old runs.

```bash
set -o pipefail
mkdir -p generated/developer-checks
export RAPN_CHECK_DIR="$(mktemp -d "$PWD/generated/developer-checks/run-XXXXXX")"
git rev-parse HEAD > "$RAPN_CHECK_DIR/core-commit.txt"
git status --short > "$RAPN_CHECK_DIR/working-tree.txt"
python --version > "$RAPN_CHECK_DIR/python-version.txt"
python -m pip freeze > "$RAPN_CHECK_DIR/environment.txt"
echo "$RAPN_CHECK_DIR"
```

A commit alone does not identify uncommitted changes. Keep the working-tree
record and the relevant diff when reporting a failure. `pipefail` ensures that
a failing command remains a failure when its output is piped through `tee`.

## 3. Run the fast automated checks

```bash
bash scripts/validation/smoke.sh 2>&1 | tee "$RAPN_CHECK_DIR/smoke.log"
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q \
  tests/test_mc_cli.py tests/test_mc_reproducibility.py \
  2>&1 | tee "$RAPN_CHECK_DIR/parallel-tests.log"
```

The first command must end with `Smoke test: PASS`. It checks imports, a single
simulation, Monte Carlo, a small campaign, packaged templates, documentation
links and compact traces. Its temporary simulation files are removed afterward.
The second command checks the worker CLI and seeded reproducibility, including
real one-worker and two-worker execution; pytest must report no failures.

## 4. Exercise the installed commands and inspect persistent outputs

This small workflow also tests project creation, model documentation and actual
Graphviz rendering. It uses two CPU workers for batch execution.

```bash
rapn-init --template 01_basics/01_minimal "$RAPN_CHECK_DIR/model"
rapn --config "$RAPN_CHECK_DIR/model/run.yaml" --steps 5 \
  --output-dir "$RAPN_CHECK_DIR/single" --save-trace --no-save-html-analysis
rapn-doc "$RAPN_CHECK_DIR/model/net.yaml" --output "$RAPN_CHECK_DIR/MODEL.md"
rapn-draw "$RAPN_CHECK_DIR/model/net.yaml" --steps 5 \
  --output-dir "$RAPN_CHECK_DIR/diagrams"
rapn-mc --config examples/monte_carlo/01_transition_duration/mc.yaml \
  --runs 2 --workers 2 --output-dir "$RAPN_CHECK_DIR/mc"
rapn-campaign --config examples/campaign/01_architecture_comparison/campaign.yaml \
  --runs 1 --workers 2 --output-dir "$RAPN_CHECK_DIR/campaign"
```

Check the results through the public API and saved JSON:

```bash
python - <<'PY'
import json
import os
from pathlib import Path
from rapn import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation

root = Path(os.environ["RAPN_CHECK_DIR"])
sim = build_simulator_from_yaml(root / "model/net.yaml", rng_seed=42)
run_simulation(sim, steps=5)
assert sim.marking["Ready"] == 0 and sim.marking["Done"] == 1
rows = json.loads((root / "mc/summary.json").read_text())
assert len(rows) == 6
assert sum(row["status"] == "completed" for row in rows) == 4
assert sum(row["status"] == "timeout" for row in rows) == 2
stats = json.loads((root / "mc/stats.json").read_text())
assert stats["runtime_metadata"]["workers"] == 2
campaign = json.loads((root / "campaign/campaign_summary.json").read_text())
assert {row["scenario"] for row in campaign} == {
    "premium_architecture", "simple_architecture"
}
assert all(row["total_runs"] == 4 for row in campaign)
assert (root / "single/trace_net/step_log.csv").is_file()
assert (root / "mc/report.html").is_file()
assert len(list((root / "diagrams").glob("*.svg"))) == 2
assert "Work" in (root / "MODEL.md").read_text()
print("Developer workflow: PASS (API, CLI, diagrams, six MC runs, eight campaign runs)")
PY
```

Inspect the following files under the printed `RAPN_CHECK_DIR`:

| File | Expected content |
| --- | --- |
| `MODEL.md` | `Ready`, `Work`, `Done` and the model structure |
| `diagrams/net_initial.svg`, `diagrams/net_final.svg` | Token moves from `Ready` to `Done` |
| `single/trace_net/step_log.csv` | Saved state history |
| `mc/report.html` | Six runs: four completed and two timeouts |
| `mc/summary.csv`, `mc/stats.json` | Seeds, outcomes and worker count |
| `campaign/campaign_summary.csv` | Two architectures, four runs each |

Open the HTML and SVG files in a browser. Two MC timeouts are expected for the
longest transition duration; they are not software errors. This MC configuration
disables PNG plots, and the campaign disables HTML. Their absence is expected.
The full suite below exercises the analysis and plotting paths as well.

## 5. Run the broad check before a handoff

```bash
bash scripts/validation/check_release.sh 2>&1 | tee "$RAPN_CHECK_DIR/release.log"
```

Expected final line: `Release checks: PASS`. This runs Ruff, the full pytest
suite with coverage, all 26 template entry points, documentation checks, a wheel
build/content check, the 10,000-step trace-size regression and a strict MkDocs
build with rendered-link validation. Use the current pytest summary as the test inventory. Review skips and strict
expected failures as well as ordinary failures; see the
[resource-semantics limitations](concepts.md#resource-admission-in-this-implementation). There is no need to run the full pytest suite again afterward.

- Coverage: `generated/coverage/html/index.html`.
- Documentation: `site/index.html`.
- Test output: `$RAPN_CHECK_DIR/release.log`.

The suite covers model loading, simulation/resource behavior, offline external
actions, CLI/API examples, statistical reports, Pygame with a dummy display,
and the executable tutorial snippets. For a packaging/dependency change, also
test both installable artifacts in new environments:

```bash
python -m build --outdir "$RAPN_CHECK_DIR/dist"
python scripts/validation/check_install.py "$RAPN_CHECK_DIR"/dist/*.whl \
  --output "$RAPN_CHECK_DIR/wheel-install"
python scripts/validation/check_install.py "$RAPN_CHECK_DIR"/dist/*.tar.gz \
  --output "$RAPN_CHECK_DIR/sdist-install"
```

Both installation checks should print `Clean install: PASS`. Initial dependency
downloads require network access. Each installation directory must be new.

## 6. Check a real Pygame window manually

Run this from a graphical desktop with the same environment activated:

```bash
unset SDL_VIDEODRIVER SDL_AUDIODRIVER
rapn-pygame examples/pygame/01_robot_scene/scene.yaml
```

- Space starts/pauses; S advances one step while paused.
- The robot moves toward the target; arrow keys move the target.
- +/- changes speed; R resets; Q/Escape closes the window.
- Check that labels and plots remain readable and controls respond.

Record **passed**, **failed**, or **not checked (no display)**. Offscreen tests
do not verify desktop interaction. Keep this viewer separate from batch jobs.

## 7. Check the separate Docker runtime

With Docker installed, running and accessible to your user:

```bash
docker version
bash scripts/validation/check_container.sh 2>&1 | tee "$RAPN_CHECK_DIR/docker.log"
```

Expected final line:

```text
Container check: PASS (final marking and six Monte Carlo outcomes on two workers)
```

The existing script builds `rapn-core:local` and uses disposable containers.
Temporary results are removed; the log above remains. The image supports
headless runs and does not contain the full test suite, Pygame or HTML/plot
extras. See [Docker usage](containers.md) for persistent host-mounted results.
If the daemon is unavailable, mark this check **not run**, not passed.

## 8. Interpret and share the result

| Evidence | What it establishes |
| --- | --- |
| Fast checks + persistent workflow | Basic installation, API/CLI, diagrams, MC, campaign and reports work |
| Broad check | Current automated regression suite and documentation pass |
| Clean wheel and sdist installs | Installed artifacts work outside the development environment |
| Real Pygame window | Desktop rendering and controls work on this machine |
| Docker check | The current runtime image works with this Docker installation |

For optional video export, also check `ffmpeg` and follow
[video generation](visualization.md#video-generation); it is not included in the
short workflow. Live ROS 2/Gazebo/MuJoCo integrations and full RA-L experiments
are outside these Core checks. Use the
[companion developer tutorial](https://github.com/mfigat/rapn-ral-2026/blob/main/docs/developer-testing.md)
for the research artifact.

Send collaborators the commit, working-tree changes, Python/OS details, exact
failed command and its log. State which manual/optional checks were skipped.
Keep complete local outputs for diagnosis; there is no need to commit them.

Common fixes: activate the intended `.venv` for a missing CLI; install Graphviz
for a missing `dot`; use a new evidence directory after an interrupted run;
reinstall the intended Core checkout if `--workers` is unrecognized. A successful
command reporting a failed/timed-out mission can be a valid scientific outcome.

The CI test matrix covers Python 3.10, 3.12 and 3.13; Python 3.11 is within
the supported package range but is not a separate CI job. The documentation
workflow also runs `node tests/js/test_interactive_tutorials.cjs` with Node 24.
Python 3.12 may warn when the process pool forks after plotting libraries start
threads. Worker reproducibility is tested across one and two processes; these
warnings do not establish safety for embedding a pool in an arbitrary threaded
host. Run studies from the standalone CLI.
