#!/usr/bin/env python3
"""Check the working tree with the same job scripts as GitHub Actions.

Default: all CI Python versions in Docker, documentation, and the application
container. --native checks only the current Python and documentation in fresh
venvs. It always reports INCOMPLETE because it omits the other matrix/container
jobs. Neither mode deploys, pushes, or modifies the source checkout.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def snapshot(root: Path, destination: Path, exclusions: list[str]) -> dict:
    untracked = git(root, "ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")
    unexpected = sorted(set(filter(None, untracked)) - set(exclusions))
    if unexpected:
        raise ValueError(
            "Stage new release files with git add before checking CI. Untracked files:\n"
            + "\n".join(unexpected)
            + "\nFor a private note use --exclude-untracked PATH (exact repository-relative path)."
        )
    files = git(root, "ls-files", "-z").decode().split("\0")
    hashes = {}
    for name in filter(None, files):
        source = root / name
        if source.is_symlink():
            raise ValueError(f"Snapshot does not support symlinks: {name}")
        if not source.exists():
            continue  # Preserve working-tree deletions.
        if not source.is_file():
            raise ValueError(f"Snapshot does not support submodules/directories: {name}")
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        hashes[name] = hashlib.sha256(target.read_bytes()).hexdigest()
    return {
        "head": git(root, "rev-parse", "HEAD").decode().strip(),
        "working_tree": git(root, "status", "--short").decode(),
        "excluded_untracked": exclusions,
        "files_sha256": hashes,
    }


def ci_config(root):
    import yaml

    ci = yaml.safe_load((root / ".github/workflows/ci.yml").read_text())
    docs = yaml.safe_load((root / ".github/workflows/pages.yml").read_text())
    if set(ci["jobs"]) != {"tests", "container"} or set(docs["jobs"]) != {"build", "deploy"}:
        raise ValueError(
            "CI jobs changed. Update the local runner before claiming complete coverage."
        )
    expected_runs = [
        (
            ci["jobs"]["tests"],
            [
                "sudo apt-get update && sudo apt-get install -y graphviz",
                "bash scripts/validation/check_ci_python.sh",
            ],
        ),
        (ci["jobs"]["container"], ["bash scripts/validation/check_container.sh"]),
        (docs["jobs"]["build"], ["bash scripts/validation/check_ci_docs.sh"]),
    ]
    for job, expected in expected_runs:
        if [step["run"].strip() for step in job["steps"] if "run" in step] != expected:
            raise ValueError("CI commands changed. Update the local runner or shared job scripts.")
    versions = ci["jobs"]["tests"]["strategy"]["matrix"]["python"]
    if not versions:
        raise ValueError("CI Python matrix is empty")
    steps = docs["jobs"]["build"]["steps"]
    node = next(
        s["with"]["node-version"]
        for s in steps
        if s.get("uses", "").startswith("actions/setup-node@")
    )
    docs_python = next(
        s["with"]["python-version"]
        for s in steps
        if s.get("uses", "").startswith("actions/setup-python@")
    )
    return [str(v) for v in versions], str(node), str(docs_python)


def clean_env():
    env = os.environ.copy()
    for key in (
        "PYTHONPATH",
        "PYTHONHOME",
        "VIRTUAL_ENV",
        "COVERAGE_PROCESS_START",
        "COVERAGE_RCFILE",
    ):
        env.pop(key, None)
    env.update(PYTHONNOUSERSITE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PIP_NO_CACHE_DIR="1")
    return env


def require_space(path, gib):
    free = shutil.disk_usage(path).free / 1024**3
    if free < gib:
        raise ValueError(
            f"Not enough free space at {path}: {free:.1f} GiB available, "
            f"at least {gib} GiB required. Remove disposable test environments "
            "or choose --output on a larger filesystem. Docker also needs free storage."
        )


def write_summary(output, data):
    try:
        (output / "summary.json").write_text(json.dumps(data, indent=2))
    except OSError as exc:
        print(
            f"Cannot save CI summary: {exc}. See the job logs and terminal output.", file=sys.stderr
        )
        return False
    return True


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--native", action="store_true", help="Partial check without Docker, current Python only"
    )
    parser.add_argument("--exclude-untracked", action="append", default=[], metavar="PATH")
    parser.add_argument(
        "--output", type=Path, help="New directory for the snapshot, logs and summary"
    )
    args = parser.parse_args(argv)
    try:
        output = args.output.resolve() if args.output else Path(tempfile.mkdtemp(prefix="rapn-ci-"))
        if args.output:
            output.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        print(f"Cannot create CI evidence directory: {exc}", file=sys.stderr)
        return 1
    print(f"CI evidence: {output}", flush=True)
    results = []
    env = clean_env()

    def run(name, command, cwd, run_env=None):
        require_space(output, 1)
        print(f"Running {name} ...", flush=True)
        log = output / f"{name}.log"
        with log.open("w") as stream:
            stream.write(json.dumps(command) + "\n")
            stream.flush()
            try:
                code = subprocess.run(
                    command, cwd=cwd, env=run_env or env, stdout=stream, stderr=subprocess.STDOUT
                ).returncode
            except OSError as exc:
                stream.write(str(exc) + "\n")
                code = 127
        results.append({"job": name, "returncode": code, "log": str(log)})
        print(f"{name}: {'PASS' if code == 0 else 'FAIL'} ({log})", flush=True)
        return code == 0

    status = "FAIL"
    try:
        require_space(output, 2 if args.native else 10)
        source = output / "source"
        source.mkdir()
        record = snapshot(ROOT, source, args.exclude_untracked)
        (output / "source.json").write_text(json.dumps(record, indent=2))
        versions, node, docs_python = ci_config(source)
        if args.native:
            version = f"{sys.version_info.major}.{sys.version_info.minor}"
            if version not in versions:
                raise ValueError(f"Python {version} is not in the CI matrix {versions}")
            venv = output / "venv"
            if not run("venv", [sys.executable, "-m", "venv", str(venv)], output):
                raise ValueError("Could not create the isolated environment")
            native_env = {
                **env,
                "PATH": str(venv / "bin") + os.pathsep + env["PATH"],
                "PYTHON": str(venv / "bin/python"),
            }
            run(
                f"python-{version}",
                ["bash", "scripts/validation/check_ci_python.sh"],
                source,
                native_env,
            )
            node_bin = shutil.which("node")
            if (
                node_bin
                and subprocess.check_output([node_bin, "--version"], text=True)
                .strip()
                .split(".")[0]
                == f"v{node}"
            ):
                run(
                    "documentation",
                    ["bash", "scripts/validation/check_ci_docs.sh"],
                    source,
                    native_env,
                )
            else:
                print(f"Documentation job omitted: Node {node} is required.", flush=True)
            status = "INCOMPLETE" if all(r["returncode"] == 0 for r in results) else "FAIL"
        else:
            if not run("docker-preflight", ["docker", "info"], output):
                raise ValueError(
                    "Docker daemon is unavailable. Start Docker or use --native for a partial check."
                )
            for version in dict.fromkeys([*versions, docs_python]):
                image = f"rapn-ci:python-{version}-node-{node}"
                if not run(
                    f"build-{version}",
                    [
                        "docker",
                        "build",
                        "-f",
                        str(source / "scripts/validation/Dockerfile.ci"),
                        "--build-arg",
                        f"PYTHON_VERSION={version}",
                        "--build-arg",
                        f"NODE_VERSION={node}",
                        "-t",
                        image,
                        str(source / "scripts/validation"),
                    ],
                    output,
                ):
                    continue
                for job, script in (
                    [(f"python-{version}", "check_ci_python.sh")] if version in versions else []
                ) + ([("documentation", "check_ci_docs.sh")] if version == docs_python else []):
                    work = output / job
                    shutil.copytree(source, work)
                    run(
                        job,
                        [
                            "docker",
                            "run",
                            "--rm",
                            "--user",
                            f"{os.getuid()}:{os.getgid()}",
                            "--mount",
                            f"type=bind,src={work},dst=/work",
                            "--workdir",
                            "/work",
                            image,
                            "bash",
                            "-c",
                            'python -m venv /work/.venv && export PATH="/work/.venv/bin:$PATH" && bash "$1"',
                            "bash",
                            f"scripts/validation/{script}",
                        ],
                        output,
                    )
            run(
                "container",
                ["bash", "scripts/validation/check_container.sh", "rapn-core:ci-check"],
                source,
            )
            status = "PASS" if all(r["returncode"] == 0 for r in results) else "FAIL"
    except (
        ValueError,
        OSError,
        subprocess.SubprocessError,
        ImportError,
        KeyError,
        StopIteration,
    ) as exc:
        print(f"CI check: {exc}", file=sys.stderr)
    finally:
        if not write_summary(output, {"status": status, "native": args.native, "jobs": results}):
            status = "FAIL"
    print(f"CI check: {status}. Logs: {output}", flush=True)
    return {"PASS": 0, "FAIL": 1, "INCOMPLETE": 2}[status]


if __name__ == "__main__":
    raise SystemExit(main())
