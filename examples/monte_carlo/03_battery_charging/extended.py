"""Compare constant and changing driving speeds with tapered charging."""

import argparse
import csv
from pathlib import Path

from illustrate import simulate

MODEL = Path(__file__).with_name("net_extended.yaml")


def generate(output, model=MODEL):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    scenarios = {
        "constant-speed": {"speed_initial": 1.0, "speed_after_switch": 1.0},
        "constant-speed-1.5": {"speed_initial": 1.5, "speed_after_switch": 1.5},
        "constant-speed-2": {"speed_initial": 2.0, "speed_after_switch": 2.0},
        "changing-speed": {},
    }
    output.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(3, 1, figsize=(9, 8), sharex=True, layout="constrained")
    summary = []
    styles = [
        ("#a45b25", "-", "Constant speed 1"),
        ("#4967a9", "--", "Constant speed 1.5"),
        ("#8d4685", "-.", "Constant speed 2"),
        ("#087e83", ":", "Speed 1 then 2"),
    ]
    for (name, overrides), (color, linestyle, label) in zip(scenarios.items(), styles, strict=True):
        rows = simulate(charging_rate=None, model=model, overrides=overrides)
        with (output / f"{name}.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        start = next(row for row in rows if row["charging"])
        summary.append(
            {
                "scenario": name,
                "charging_observed_at": start["time"],
                "cycle_completed_at": rows[-1]["time"],
                "minimum_battery": min(row["battery"] for row in rows),
            }
        )
        times = [r["time"] for r in rows]
        axes[0].plot(
            times,
            [r["battery"] for r in rows],
            color=color,
            linestyle=linestyle,
            linewidth=2,
            label=label,
        )
        axes[1].step(
            times,
            [r["speed"] for r in rows],
            where="post",
            color=color,
            linestyle=linestyle,
            linewidth=2,
        )
        axes[2].step(
            times,
            [r["charge_rate"] - r["consumption_rate"] for r in rows],
            where="post",
            color=color,
            linestyle=linestyle,
            linewidth=2,
        )
        print(
            f"{name}: charging at {start['time']:.1f}, "
            f"cycle complete at {rows[-1]['time']:.1f}, "
            f"minimum energy {min(r['battery'] for r in rows):.1f}"
        )
    axes[0].axhline(30, color="#7b5367", ls="--", lw=1)
    axes[0].set(
        ylabel="Energy (model units)", title="Speed-dependent consumption and tapered charging"
    )
    axes[0].legend(loc="upper left", ncol=2, fontsize=9)
    axes[1].set(ylabel="Speed (model units)")
    axes[2].set(ylabel="Signed rate (energy / time)", xlabel="Simulation time (model units)")
    axes[2].axhline(0, color="#777777", lw=0.7)
    for ax in axes:
        ax.grid(alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(output / "battery-extended.png", dpi=180)
    plt.close(fig)
    with (output / "summary.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=MODEL)
    parser.add_argument("--output", type=Path, default=Path("generated/battery-extended"))
    args = parser.parse_args()
    generate(args.output, args.model)
