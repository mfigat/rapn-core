#!/usr/bin/env python3
"""Run selected packaged examples and export observed resource reservations."""

import argparse
import contextlib
import csv
import hashlib
import io
import json
from pathlib import Path

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation

EXAMPLES = [
    ("01_basics/04_resources.yaml", "Resource rates and reservation"),
    ("01_basics/05_transition_failure.yaml", "Stochastic completion failure and recovery"),
    ("02_features/03_transition_instances.yaml", "Concurrent transition instances"),
    ("03_hybrid_dynamics/01_mass_spring_damper.yaml", "Mass spring damper"),
    ("03_hybrid_dynamics/soft_gripper/01_simple.yaml", "Soft gripper dynamics"),
    ("05_advanced/01_complex_resource_mission.yaml", "Resource-constrained mission"),
    ("05_advanced/05_msr_resource_reservation.yaml", "Reduced MSR resource competition"),
]


class Observer:
    def __init__(self):
        self.rows = []

    def snapshot(self, s):
        self.rows.append(
            dict(
                time=s.time,
                marking=dict(s.marking),
                reserved_resources=dict(getattr(s, "_reserved_resources", {})),
            )
        )

    on_initial = snapshot
    on_step = snapshot
    on_final = snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        parser.error("Use an empty output directory to preserve previous evidence")
    root = Path(__file__).resolve().parents[2]
    rows = []
    for relative, feature in EXAMPLES:
        path = root / "src/rapn/templates" / relative
        observer = Observer()
        sim = build_simulator_from_yaml(path)
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            run_simulation(sim, steps=40, observers=[observer])
        name = relative.removesuffix(".yaml").replace("/", "__")
        (output / (name + ".json")).write_text(json.dumps(observer.rows, indent=2))
        (output / (name + ".log")).write_text(log.getvalue())
        peak = max(
            (max(row["reserved_resources"].values(), default=0) for row in observer.rows), default=0
        )
        rows.append(
            dict(
                template=relative,
                feature=feature,
                steps_limit=40,
                peak_reservation=peak,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                trace=name + ".json",
            )
        )
        if relative.endswith("05_msr_resource_reservation.yaml"):
            assert peak >= 4, "Expected nonzero reservation"
            reserved_rows = [
                r
                for r in observer.rows
                if r["reserved_resources"].get("energy", 0) >= 4 and r["marking"]["Delivered"] == 0
            ]
            assert reserved_rows and reserved_rows[0]["marking"]["Sample2Ready"] == 1, (
                "Second job must wait during the first reservation"
            )
            assert sim.marking["Delivered"] == 2, "Both samples must eventually be delivered"
            assert abs(sim.marking["energy"] - 2) < 1e-8, "Energy balance must be 6-4+4-4=2"
    with (output / "examples.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (output / "README.md").write_text(
        "# RAPN executed example evidence\n\nThese are short execution checks, not cross-fidelity validation. Reservation is read from the engine internal diagnostic state. The new MSR example additionally asserts competition, two deliveries and the final energy balance. Stochastic failure examples may not exercise every branch in a short run. No explicit data-arc support is established by this report.\n\n| Template | Feature | Peak reservation |\n|---|---|---|\n"
        + "".join(
            f"| {r['template']} | {r['feature']} | {r['peak_reservation']:g} |\n" for r in rows
        )
    )
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
