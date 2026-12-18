"""Compare full resource admission with explicitly shortened charging."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from rapn.io.yaml_loader import build_simulator_from_yaml

MODEL = Path(__file__).with_name("resource_limits.yaml")


def charging(initial, *, partial=False):
    sim = build_simulator_from_yaml(MODEL, marking_overrides={"energy": initial}, rng_seed=42)
    if partial:
        sim.transitions["Charge"].duration = min(1.0, (100.0 - initial) / 5.0)
    sim.check_enabled_for_next_step()
    rows = [{"time": 0.0, "energy": initial}]
    for _ in range(20):
        if sim.terminated:
            break
        sim.step()
        rows.append({"time": sim.time, "energy": sim.marking["energy"]})
    return sim, rows


def generate(output):
    output.mkdir(parents=True, exist_ok=False)
    summary = []
    traces = {}
    for initial in (94, 95, 96):
        for partial in (False, True):
            sim, rows = charging(initial, partial=partial)
            expected = (
                min(100, initial + 5) if partial else (initial + 5 if initial <= 95 else initial)
            )
            assert abs(sim.marking["energy"] - expected) < 1e-8
            assert sim.marking.get("_resource_error", 0) == 0
            accepted = partial or initial <= 95
            assert sim.marking["Done"] == int(accepted)
            assert sim.marking["Ready"] == int(not accepted)
            label = f"{initial}-{'partial' if partial else 'full'}"
            traces[label] = rows
            summary.append(
                {
                    "initial": initial,
                    "partial": partial,
                    "accepted": accepted,
                    "final": sim.marking["energy"],
                }
            )
            with (output / f"{label}.csv").open("w") as handle:
                writer = csv.DictWriter(handle, fieldnames=["time", "energy"])
                writer.writeheader()
                writer.writerows(rows)
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    for ax, partial in zip(axes, (False, True), strict=True):
        for initial in (94, 95, 96):
            rows = traces[f"{initial}-{'partial' if partial else 'full'}"]
            ax.plot(
                [r["time"] for r in rows],
                [r["energy"] for r in rows],
                marker=".",
                label=f"Initial {initial}",
            )
        ax.axhline(100, color="black", linestyle="--", linewidth=1)
        ax.set(
            title="Explicitly shortened duration" if partial else "Full-duration reservation",
            xlabel="Model time",
            ylim=(93, 101),
        )
        ax.legend()
    axes[0].set_ylabel("Energy")
    fig.tight_layout()
    fig.savefig(output / "charging-limits.png", dpi=180)
    plt.close(fig)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(generate(args.output), indent=2))
