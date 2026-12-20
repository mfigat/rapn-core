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


MISSION_CAPACITIES = (30, 40, 50)
MISSION_STEPS = (0.5, 0.1, 0.05)
MISSION_VARIANTS = (("standard", 1.0), ("quadratic", 0.5), ("quadratic", 1.0), ("quadratic", 2.0))


def mission_model(capacity, profile="standard", delta_t=0.5, speed=1.0):
    if capacity <= 0 or speed <= 0 or delta_t <= 0:
        raise ValueError("Capacity, speed and simulation step must be positive")
    if profile not in {"standard", "quadratic"}:
        raise ValueError("Unknown energy model")
    result = model(capacity)
    result["delta_t"] = delta_t
    if profile == "quadratic":
        result["marking"].update(v=speed, distance=10.0, idle_power=1.0, drag_factor=1.0)
    travel_time = 10.0 / speed if profile == "quadratic" else 10.0
    for transition in result["transitions"]:
        if transition["name"] == "Collect":
            transition["duration"] = 5.0
        else:
            # Core duration is a literal: derive it from the same speed as the rate.
            transition["duration"] = travel_time
            transition["resource_rates"]["energy"] = (
                "-(idle_power + drag_factor * v**2)" if profile == "quadratic" else -2.0
            )
    return result


def mission_key(capacity, profile, delta_t, speed=1.0):
    suffix = f"-v{speed:g}" if profile == "quadratic" else ""
    return f"mission-{capacity}-{profile}{suffix}-dt{delta_t:g}".replace(".", "p")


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
                    executing=[
                        {"name": t.name, "start": t.start_time, "duration": t.duration}
                        for t in sim.active_transitions
                    ],
                )
            )

        def on_final(self, sim):
            pass

    run_simulation(sim, 2000, observers=[Recorder()])
    assert sim.marking["_resource_error"] == 0
    return {
        "frames": frames,
        "events": [
            {"name": e["name"], "start": e["start_time"], "end": e["end_time"]}
            for e in sim._trace.transition_execution_log
            if e["name"] in {"Drive", "Collect", "Return"} and e["end_time"] is not None
        ],
    }


def generate(destination=DEST):
    destination.mkdir(parents=True, exist_ok=True)
    models = destination / "models"
    models.mkdir(exist_ok=True)
    data = {
        "schema": 3,
        "mission_cases": {},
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
    for capacity in MISSION_CAPACITIES:
        for profile, speed in MISSION_VARIANTS:
            for delta_t in MISSION_STEPS:
                key = mission_key(capacity, profile, delta_t, speed)
                path = models / f"{key}.yaml"
                path.write_text(
                    yaml.safe_dump(
                        mission_model(capacity, profile, delta_t, speed), sort_keys=False
                    )
                )
                data["replays"][key] = replay(path)
                data["mission_cases"][key] = {
                    "capacity": capacity,
                    "profile": profile,
                    "delta_t": delta_t,
                    "speed": speed,
                    "drive_rate": 1 + speed**2 if profile == "quadratic" else 2.0,
                    "collect_rate": 1.0,
                    "durations": {"Drive": 10.0 / speed, "Collect": 5.0, "Return": 10.0 / speed},
                    "model": f"models/{key}.yaml",
                }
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
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--mission-output",
        type=Path,
        help="Write one quadratic-speed model instead of rebuilding the labs",
    )
    parser.add_argument("--capacity", type=float, default=50.0)
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--delta-t", type=float, default=0.5)
    args = parser.parse_args()
    if args.mission_output:
        output = args.mission_output
        result = mission_model(args.capacity, "quadratic", args.delta_t, args.speed)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x") as stream:
            stream.write(yaml.safe_dump(result, sort_keys=False))
        print(f"Mission model written to: {output}")
    else:
        generate()
        print("Tutorial data: 36 deterministic replays and 300 seeded MC runs generated")
