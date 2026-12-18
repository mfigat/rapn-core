"""Regenerate static tutorials using RAPN; no browser-side simulation."""

from __future__ import annotations

import hashlib
import json
import tempfile
import zipfile
from importlib.metadata import version
from pathlib import Path

import yaml

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.mc.runner import run_monte_carlo
from rapn.simulation.runner import run_simulation

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "docs/assets/interactive"
DESIGNS = {"battery": (2.0, 3.0), "solar": (1.0, 4.0), "rtg": (0.75, 3.0)}


def model(capacity, design="battery", stochastic=False):
    rate, duration = DESIGNS[design]
    transitions = []
    for name, src, dst, seconds, debit in [
        ("Drive", "Ready", "AtSample", duration, rate),
        ("Collect", "AtSample", "Collected", 2.0, 1.0),
        ("Return", "Collected", "Delivered", duration, rate),
    ]:
        transitions.append(
            dict(
                name=name,
                input_arcs={src: 1},
                output_arcs={dst: 1},
                duration=seconds,
                resource_rates={"energy": -debit},
                resource_limits={"energy": [0, capacity]},
                completion_probability=0.92 if stochastic else 1.0,
                completion_failure_output_arcs={"Failed": 1},
            )
        )
    return dict(
        delta_t=0.5,
        selection_policy="priority",
        resource_places=["energy"],
        marking=dict(Ready=1, AtSample=0, Collected=0, Delivered=0, Failed=0, energy=capacity),
        transitions=transitions,
    )


def replay(path):
    sim = build_simulator_from_yaml(path, rng_seed=42)
    frames = []

    class Recorder:
        def on_initial(self, sim):
            self.on_step(sim)

        def on_step(self, sim):
            frames.append(
                dict(
                    time=sim.time,
                    marking=dict(sim.marking),
                    active=[t.name for t in sim.active_transitions],
                )
            )

        def on_final(self, sim):
            pass

    run_simulation(sim, 100, observers=[Recorder()])
    assert sim.marking["_resource_error"] == 0
    return frames


def generate(destination=DEST):
    destination.mkdir(parents=True, exist_ok=True)
    models = destination / "models"
    models.mkdir(exist_ok=True)
    data = {
        "schema": 1,
        "core_version": version("rapn-core"),
        "seed": 42,
        "runs_per_configuration": 50,
        "replays": {},
        "experiments": {},
        "hashes": {},
    }
    source = ROOT / "src/rapn"
    digest = hashlib.sha256()
    for p in sorted(source.rglob("*.py")):
        digest.update(str(p.relative_to(source)).encode())
        digest.update(p.read_bytes())
    data["core_python_sha256"] = digest.hexdigest()
    for capacity in (10, 18):
        path = models / f"mission-{capacity}.yaml"
        path.write_text(yaml.safe_dump(model(capacity), sort_keys=False))
        data["replays"][str(capacity)] = replay(path)
    with tempfile.TemporaryDirectory(prefix="rapn-tutorial-") as temporary:
        for capacity in (10, 18):
            for design in DESIGNS:
                key = f"{design}-{capacity}"
                path = models / f"{key}.yaml"
                path.write_text(yaml.safe_dump(model(capacity, design, True), sort_keys=False))
                cfg = dict(
                    model=f"models/{key}.yaml",
                    runs=50,
                    steps=100,
                    seed=42,
                    max_time=50,
                    workers=1,
                    save_final_marking=True,
                    success={"places": {"Delivered": 1}},
                    failure={"places": {"Failed": 1}},
                    report={"html": False, "analysis": False, "plots": False},
                    output_dir=f"results/{key}",
                )
                (destination / f"mc-{key}.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
                result = run_monte_carlo(
                    dict(cfg, model=str(path.resolve()), output_dir=str(Path(temporary) / key))
                )
                data["experiments"][key] = [
                    dict(
                        run_id=r.run_id,
                        seed=r.seed,
                        status=r.status,
                        termination_reason=r.termination_reason,
                        time=r.final_time,
                        delivered=r.final_marking["Delivered"],
                        energy=r.final_marking["energy"],
                        resource_error=r.final_marking["_resource_error"],
                    )
                    for r in result.runs
                ]
    for path in sorted(destination.rglob("*.yaml")):
        data["hashes"][str(path.relative_to(destination))] = hashlib.sha256(
            path.read_bytes()
        ).hexdigest()
    (destination / "data.json").write_text(json.dumps(data, indent=2) + "\n")
    with zipfile.ZipFile(destination / "tutorial-inputs.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(destination.rglob("*.yaml")) + [destination / "data.json"]:
            info = zipfile.ZipInfo(str(path.relative_to(destination)), (2026, 12, 18, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    return data


if __name__ == "__main__":
    generate()
    print("Tutorial data: 2 deterministic replays and 300 seeded MC runs generated")
