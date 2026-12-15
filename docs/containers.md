# Run RAPN in Docker

The optional image contains RAPN, its runtime dependencies and the example
models. It supports headless execution, CSV/JSON traces, Monte Carlo summaries,
campaigns and model documentation. Python installation remains available for
interactive development.

The initial container configuration has not been built locally because the
preparation environment cannot access the Docker daemon. The CI container job
builds the image and checks the outputs of a minimal run and a six-run study.
Treat that job's first successful run as the container validation gate.

## Quick runtime validation

From the `rapn-core` repository root, with Docker running:

```bash
docker version
bash scripts/validation/check_container.sh
```

The script builds the separate `rapn-core:local` image and runs disposable
containers. It checks the unprivileged default user, the minimal model's final
marking, and six Monte Carlo runs on two workers (four completed, two timed out).
The expected final message is:

```text
Container check: PASS (final marking and six Monte Carlo outcomes on two workers)
```

Temporary check outputs are removed. The following manual commands keep results
on your computer. Each `docker run --rm` starts a new container and removes it
after the command exits; the built image remains available. This runtime check
does not execute the full test suite. For that and the real Pygame window, use
[the laptop validation guide](local-testing.md).

## Build the image

Install Docker, obtain this repository and run from its root:

```bash
docker build -t rapn-core:local .
docker run --rm rapn-core:local rapn --help
```

The build downloads the official Python base image and Python dependencies.
The resulting image runs without a network connection. A Dockerfile is a build
recipe; it needs the repository's source files. A published image would allow
users to skip the build, once a registry release is available.

## Run the minimal example

The following Bash commands preserve results in the current repository:

```bash
mkdir -p generated/docker
docker run --rm --network none --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$PWD/generated/docker,dst=/results" \
  rapn-core:local rapn /opt/rapn/examples/headless/01_minimal/net.yaml \
  --steps 5 --output-dir /results/first-run --save-trace --no-save-html-analysis
```

Inspect `generated/docker/first-run/trace_net/step_log.csv` on the host. The final
marking is `Ready=0`, `Done=1`. The user option writes files with your host UID/GID;
without it, the image defaults to the unprivileged user with UID 10001.

## Monte Carlo analysis

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$PWD/generated/docker,dst=/results" \
  rapn-core:local rapn-mc \
  --config /opt/rapn/examples/monte_carlo/01_transition_duration/mc.yaml \
  --runs 2 --workers 2 --output-dir /results/mc --no-html --no-analysis
```

`summary.csv` contains six runs: four completed and two timeouts at the configured
step horizon. Here `--workers 2` overrides the example's `workers: 1` YAML setting
and runs two worker processes. Use an explicit count when sharing CPU resources
between containers. See the [worker options](tutorials/04-monte-carlo.md#10-parallel-workers).

## Use your own models

Mount the model directory read-only and write outputs to a separate directory:

```bash
docker run --rm --network none --user "$(id -u):$(id -g)" \
  --mount "type=bind,src=$PWD/examples/headless/02_resources,dst=/models,readonly" \
  --mount "type=bind,src=$PWD/generated/docker,dst=/results" \
  rapn-core:local rapn /models/net.yaml --steps 100 \
  --output-dir /results/resources --save-trace --no-save-html-analysis
```

## Image scope and research releases

Pygame, HTML/plot generation, ROS 2 and Gazebo require additional dependencies
and are outside this image. Use `.[viz]` or `.[pygame]` in a Python environment
for these features. A simulator image should be maintained with the future `rapn-ros2` package so
its ROS distribution, middleware, simulator and bridge can be versioned together.

For an archived experiment, record the image digest, RAPN version, model inputs
and seeds. This Dockerfile constrains Python runtime dependencies to the recorded
Python 3.12/Linux snapshot; its Python base tag can still change. For an immutable
release, pass a verified base-image digest using `--build-arg PYTHON_IMAGE=...`
and archive the built image's digest. See Docker's guidance on
[pinning base images](https://docs.docker.com/build/building/best-practices/#pin-base-image-versions).

Run the local container check when the Docker daemon is accessible:

```bash
bash scripts/validation/check_container.sh
```
