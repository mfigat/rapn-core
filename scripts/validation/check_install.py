#!/usr/bin/env python3
"""Install one built artifact in a new venv and exercise base-package commands.

This check downloads normal runtime dependencies from the configured pip index.
It does not install visualization, test or ROS dependencies.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import venv
from pathlib import Path

PROBE = """
import importlib.util
import importlib.metadata
import json
import sys
import subprocess
from pathlib import Path
import rapn
from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation
assert Path(rapn.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()), rapn.__file__
assert sys.prefix != sys.base_prefix
assert importlib.metadata.version("rapn-core") == "0.2.0"
assert importlib.util.find_spec("pygame") is None
assert importlib.util.find_spec("manim") is None
assert importlib.util.find_spec("plotly") is None
sim = build_simulator_from_yaml("project/net.yaml", rng_seed=42)
run_simulation(sim, steps=5)
assert sim.marking["Ready"] == 0 and sim.marking["Done"] == 1
assert "Work" in Path("MODEL.md").read_text()
assert Path("trace/trace_net/step_log.csv").is_file()
missing_renderer = subprocess.run([sys.executable, "-m", "rapn.client.animate_cli", "project/net.yaml", "--trace", "trace/trace_net/trace.json", "--output", "absent.mp4"], capture_output=True, text=True)
assert missing_renderer.returncode == 1, missing_renderer.stderr
assert "Manim renderer is not installed" in missing_renderer.stderr
assert not Path("absent.mp4").exists()
rows = json.loads(Path("mc/summary.json").read_text())
assert len(rows) == 2 and all(r["status"] == "completed" for r in rows)
campaign = json.loads(Path("architecture/generated/campaign/campaign_summary.json").read_text())
assert {r["scenario"] for r in campaign} == {"premium_architecture", "simple_architecture"}
assert all(r["total_runs"] == 20 and r["timeout_rate"] == 0 for r in campaign)
external_mc = json.loads(Path("architecture/generated/mc/summary.json").read_text())
assert len(external_mc) == 20
assert Path("architecture/generated/single/trace_net/step_log.csv").is_file()
print(json.dumps({"python": sys.version, "engine": rapn.__file__, "marking": sim.marking,
                  "distribution": importlib.metadata.version("rapn-core"),
                  "mc_runs": len(rows), "external_mc_runs": len(external_mc),
                  "external_campaign_runs": sum(r["total_runs"] for r in campaign),
                  "status": "passed"}, indent=2))
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path, help="Built .whl or .tar.gz")
    parser.add_argument("--output", type=Path, required=True, help="New validation directory")
    args = parser.parse_args()
    artifact = args.artifact.resolve()
    if not artifact.is_file():
        parser.error(f"Artifact not found: {artifact}")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    environment = output / "venv"
    venv.EnvBuilder(with_pip=True, system_site_packages=False).create(environment)
    bin_dir = environment / ("Scripts" if os.name == "nt" else "bin")
    python = bin_dir / ("python.exe" if os.name == "nt" else "python")
    env = os.environ.copy()
    for key in (
        "PYTHONPATH",
        "PYTHONHOME",
        "VIRTUAL_ENV",
        "COVERAGE_PROCESS_START",
        "COVERAGE_RCFILE",
    ):
        env.pop(key, None)
    env.update(PYTHONNOUSERSITE="1", PIP_DISABLE_PIP_VERSION_CHECK="1")
    env["PATH"] = str(bin_dir) + os.pathsep + env["PATH"]
    work = output / "work"
    work.mkdir()

    def run(*command):
        result = subprocess.run(
            command, cwd=work, env=env, capture_output=True, text=True, timeout=300
        )
        with (output / "commands.log").open("a") as log:
            log.write("\n" + " ".join(map(str, command)) + "\n" + result.stdout + result.stderr)
        if result.returncode:
            raise RuntimeError(f"Command failed: {command}; see {output / 'commands.log'}")
        return result.stdout

    run(str(python), "-m", "pip", "install", str(artifact))
    run(str(python), "-m", "pip", "check")
    for module in ("cli", "init_cli", "mc_cli", "campaign_cli", "doc_cli", "animate_cli"):
        run(str(python), "-m", f"rapn.client.{module}", "--help")
    run(str(python), "-m", "rapn.client.init_cli", "--template", "01_basics/01_minimal", "project")
    run(
        str(python),
        "-m",
        "rapn.client.cli",
        "--config",
        "project/run.yaml",
        "--steps",
        "5",
        "--output-dir",
        str(work / "trace"),
        "--save-trace",
        "--trace-detail",
        "full",
        "--step-log-interval",
        "1",
        "--save-trace-json",
        "--no-save-html-analysis",
    )
    run(str(python), "-m", "rapn.client.doc_cli", "project/net.yaml", "--output", "MODEL.md")
    (work / "mc.yaml").write_text(
        "model: project/net.yaml\nruns: 2\nsteps: 5\nseed: 42\nworkers: 1\n"
    )
    run(
        str(python),
        "-m",
        "rapn.client.mc_cli",
        "--config",
        "mc.yaml",
        "--output-dir",
        str(work / "mc"),
        "--no-html",
        "--no-analysis",
    )
    root = Path(__file__).resolve().parents[2]
    external = work / "architecture"
    run(str(python), str(root / "scripts/models/create_campaign_project.py"), str(external))
    suffix = ".exe" if os.name == "nt" else ""
    for tool, config, output_name in (
        ("rapn", "run.yaml", "single"),
        ("rapn-mc", "mc.yaml", "mc"),
        ("rapn-campaign", "campaign.yaml", "campaign"),
    ):
        run(
            str(bin_dir / (tool + suffix)),
            "--config",
            str(external / config),
            "--output-dir",
            str(external / "generated" / output_name),
        )
    result = run(str(python), "-c", PROBE)
    (output / "result.json").write_text(result)
    print(f"Clean install: PASS ({artifact.name}); evidence: {output / 'result.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
