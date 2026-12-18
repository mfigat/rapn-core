"""Compare a finite mission grid with an independent analytical energy budget."""

import argparse
import copy
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import yaml

from rapn.io.yaml_loader import build_simulator_from_yaml
from rapn.simulation.runner import run_simulation


def check_budget(output_dir: Path) -> dict:
    """Write observations to a new directory; raise on any contract mismatch."""
    original = yaml.safe_load(Path(__file__).with_name("mission.yaml").read_text())
    output_dir.mkdir(parents=True, exist_ok=False)
    rows = []
    with TemporaryDirectory(prefix="rapn-budget-") as temporary:
        model_path = Path(temporary) / "model.yaml"
        for energy in range(6, 19):
            for half_duration in range(2, 11):
                duration = half_duration / 2
                model = copy.deepcopy(original)
                model["marking"]["energy"] = energy
                for transition in model["transitions"]:
                    transition["resource_limits"]["energy"] = [0, energy]
                    if transition["name"] == "Return":
                        transition["duration"] = duration
                model_path.write_text(yaml.safe_dump(model))
                simulator = build_simulator_from_yaml(model_path, rng_seed=42)
                run_simulation(simulator, 100)
                # Drive: 3*2; Collect: 2*1; Return: duration*2.
                # Do not derive this oracle from the engine's reservation routine.
                budget = 8 + 2 * duration
                expected = energy >= budget
                observed = simulator.marking["Delivered"] == 1
                valid = observed == expected and simulator.marking["_resource_error"] == 0
                if observed:
                    valid = (
                        valid
                        and abs(simulator.marking["energy"] - (energy - budget)) < 1e-10
                        and abs(simulator.time - (5 + duration)) < 1e-10
                    )
                if not valid:
                    raise RuntimeError(
                        f"Budget mismatch: energy={energy}, return_duration={duration}, "
                        f"time={simulator.time}, marking={simulator.marking}"
                    )
                rows.append(
                    dict(
                        initial_energy=energy,
                        return_duration=duration,
                        analytical_budget=budget,
                        expected_delivery=int(expected),
                        observed_delivery=int(observed),
                        final_energy=simulator.marking["energy"],
                        final_time=simulator.time,
                        resource_error=simulator.marking["_resource_error"],
                    )
                )
    with (output_dir / "energy-boundary.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    summary = {
        "cases": len(rows),
        "matches": len(rows),
        "resource_errors": 0,
        "scope": "Sequential constant-rate actions; step-aligned durations; finite grid only.",
        "energy_grid": list(range(6, 19)),
        "return_duration_grid": [value / 2 for value in range(2, 11)],
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("generated/resource-accounting"))
    args = parser.parse_args()
    print(json.dumps(check_budget(args.output_dir), indent=2))


if __name__ == "__main__":
    main()
