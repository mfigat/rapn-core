"""Validate one shared graph, both adapters, and the fixed-distance speed exercise."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import yaml
from prepare import BASE, prepare, variant

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.pygame.adapter import RAPNPygameAdapter


def trace(sim):
    sim.check_enabled_for_next_step()
    rows = [{"time": sim.time, "marking": dict(sim.marking)}]
    for _ in range(100):
        if sim.terminated:
            break
        sim.step()
        rows.append({"time": sim.time, "marking": dict(sim.marking)})
    if not sim.terminated:
        raise AssertionError("Example did not terminate")
    return rows


def validate(output):
    prepare(output)
    results = {}
    for name, count, time, energy, delivered in (
        ("nominal", 17, 8, 4, 1),
        ("limited", 11, 5, 2, 0),
    ):
        model = output / f"{name}.yaml"
        rows = trace(build_simulator_from_yaml(model, rng_seed=42))
        adapter = RAPNPygameAdapter(model, simulation={"rng_seed": 42})
        observed = [{"time": adapter.time, "marking": adapter.marking}]
        for _ in range(100):
            if adapter.terminated:
                break
            adapter.step()
            observed.append({"time": adapter.time, "marking": adapter.marking})
        assert len(rows) == len(observed) == count
        assert rows == observed
        final = rows[-1]
        assert final["time"] == time
        assert final["marking"]["energy"] == energy
        assert final["marking"]["Delivered"] == delivered
        assert final["marking"].get("_resource_error", 0) == 0
        results[name] = {"states": count, **final}
        (output / f"trace-{name}.json").write_text(json.dumps(rows, indent=2) + "\n")
    expected = {
        (1, 20): (1, 0),
        (1, 24): (1, 4),
        (1, 30): (1, 10),
        (1.5, 20): (0, 7),
        (1.5, 24): (1, 0),
        (1.5, 30): (1, 6),
        (2, 20): (0, 4.5),
        (2, 24): (0, 8.5),
        (2, 30): (1, 1),
    }
    speed_rows = []
    base = yaml.safe_load(BASE.read_text())
    for (speed, energy), (delivered, remaining) in expected.items():
        model = variant(base, energy=energy, speed=speed)
        path = output / f"speed-{speed}-{energy}.yaml"
        path.write_text(yaml.safe_dump(model, sort_keys=False))
        rows = trace(build_simulator_from_yaml(path, rng_seed=42))
        final = rows[-1]
        assert final["marking"]["Delivered"] == delivered
        assert abs(final["marking"]["energy"] - remaining) < 1e-8
        assert final["marking"].get("_resource_error", 0) == 0
        if delivered:
            assert abs(final["time"] - (2 + 6 / speed)) < 1e-8
        speed_rows.append(
            {
                "speed": speed,
                "initial_energy": energy,
                "delivered": delivered,
                "remaining_energy": remaining,
                "time": final["time"],
                "on_time": bool(delivered and final["time"] <= 6),
            }
        )
    results["speed_exercise"] = speed_rows
    (output / "validation.json").write_text(json.dumps(results, indent=2) + "\n")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    print(json.dumps(validate(args.output), indent=2))
