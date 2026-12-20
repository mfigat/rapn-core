# Installation

RAPN Core requires **Python 3.10+**. The release preparation was tested on Linux with
Python 3.12; other platforms are not claimed as locally verified. Obtain this
source checkout or a source archive, then open a terminal at its root.
The Python distribution is `rapn-core`; the import namespace and CLI remain `rapn`.

## Obtain the source

```bash
git clone https://github.com/mfigat/rapn-core.git
cd rapn-core
```

Alternatively, download and extract the source archive from a GitHub release or
its Zenodo record. Install from that extracted directory using the commands below.
This release does not rely on a package published to PyPI.
For source-checkout testing, clone the repository. If it is private, use your
authorized GitHub account or SSH access; tagged releases may not yet be available.

## Minimal headless environment

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
rapn --help
```

On Windows, the activation command is `.venv\Scripts\Activate.ps1` in
PowerShell; the repository shell helpers require Bash. On Debian/Ubuntu, install
`python3-venv` if virtual-environment creation is unavailable. Initial dependency
installation needs network access or a prepared Python package cache.

Continue with [your first execution](getting-started.md), or install a regular copy
with `python -m pip install .` and follow [external models and campaigns](tutorials/08-external-projects.md).
There is no dependency
on the private repository, a ROS installation, or a graphical display for this path.

## Container option

For headless execution without a local Python installation, see
[Run RAPN in Docker](containers.md). The image includes models and runtime
dependencies; it is separate from the ROS 2/Gazebo environment.

## Optional features

| Extra | Install command | Purpose |
| --- | --- | --- |
| Visualization | `python -m pip install -e '.[viz]'` | Graphviz wrapper, Matplotlib and Plotly |
| Interactive scenes | `python -m pip install -e '.[pygame]'` | Pygame |
| Documentation | `python -m pip install -e '.[docs]'` | MkDocs Material |
| Development | `python -m pip install -e '.[dev]'` | pytest, Ruff and package builds |

Full development installation:

```bash
python -m pip install -e '.[dev,viz,pygame,docs]'
bash scripts/validation/check_release.sh
```

Graph rendering also needs the system Graphviz binary. Video rendering needs
FFmpeg. On Ubuntu/Debian, install the features you intend to use:

```bash
sudo apt install graphviz ffmpeg
```

Pygame interactive sessions require a display. Tests can use SDL's dummy driver.
[External actions](external-actions.md) demonstrates external actions without middleware.
ROS 2, Nav2 and Gazebo are not dependencies. The demonstrated research integration
is intended for the separate, not-yet-public `rapn-ros2` package; see
[ROS 2 Integration](integrations/ros2.md).

## Read the documentation locally

Follow [the local preview tutorial](pages.md#build-and-preview-locally) to open
this documentation in your browser. It uses a separate environment and does
not require installing RAPN, running experiments or enabling GitHub Pages.

## Check which RAPN is imported

This matters when several checkouts coexist:

```bash
python -c "import rapn; print(rapn.__file__)"
```

The path must point to `src/rapn` in this checkout, or to the installed wheel in
your selected environment. Remove an inherited `PYTHONPATH` if it selects another copy.

## Optional Manim replay

From a source checkout (no claim of a published PyPI release):

```bash
# Debian/Ubuntu native packages; install with your system package manager.
sudo apt-get install build-essential python3-dev pkg-config libcairo2-dev libpango1.0-dev graphviz ffmpeg fonts-dejavu-core
python -m pip install -e '.[manim]'
rapn-animate --help
```

Manim is deliberately excluded from `all`, `viz`, `pygame` and the base install:
it has additional native dependencies. The optional range is Manim Community
0.19-0.21; package resolution must respect each release's Python requirement.
The tested renderer environment is Linux, Python 3.12.3, Manim 0.21.0 (requires
Python >=3.11), Cairo 1.18.0, Pango 1.52.1, Graphviz 2.43.0, FFmpeg 6.1.1 and
DejaVu Sans. Older compatible Manim on Python 3.10 has not been render-tested;
use Python 3.12 for the verified workflow. Base Python support remains unchanged.
Neither LaTeX nor the Python `graphviz` package is needed by replay. A successful
help command checks the CLI only; run the [mission tutorial](tutorials/06-trace-animation.md)
to verify the renderer and native libraries.
