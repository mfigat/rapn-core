"""Generate the battery tutorial figures and their underlying simulation data."""

import argparse
import csv
from pathlib import Path

from rapn import build_simulator_from_yaml

MODEL = Path(__file__).with_name("net.yaml")


def simulate(charging_rate=10.0, max_steps=1000, model=MODEL, overrides=None):
    """Record one cycle, stopping at the first completed recharge."""
    sim = build_simulator_from_yaml(model, rng_seed=42)
    if charging_rate is not None:
        sim.marking["battery_charging_rate"] = charging_rate
    sim.marking.update(overrides or {})
    sim.check_enabled_for_next_step()
    rows = []
    for _ in range(max_steps + 1):
        rows.append(
            {
                "time": sim.time,
                "battery": sim.marking["battery"],
                "charging": sim.marking["charging"],
                "fully_recharged": sim.marking["fully_recharged"],
            }
        )
        for name in ("speed", "drive_elapsed", "consumption_rate", "charge_rate"):
            if name in sim.marking:
                rows[-1][name] = sim.marking[name]
        if sim.marking["fully_recharged"]:
            return rows
        if len(rows) <= max_steps:
            sim.step()
    raise RuntimeError(f"Recharge did not finish within {max_steps} steps")


def generate(output, model=MODEL):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    output.mkdir(parents=True, exist_ok=True)
    colors = {5.0: "#a45b25", 10.0: "#087e83"}
    trajectories = {rate: simulate(rate, model=model) for rate in colors}
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.labelcolor": "#233344",
            "text.color": "#233344",
            "svg.fonttype": "none",
        }
    )
    summary = []
    for rate, rows in trajectories.items():
        with (output / f"trace-charge-{rate:g}.csv").open("w", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        start = next(row["time"] for row in rows if row["charging"])
        summary.append(
            {
                "charging_rate": rate,
                "charging_observed_at": start,
                "cycle_completed_at": rows[-1]["time"],
                "minimum_battery": min(row["battery"] for row in rows),
                "final_battery": rows[-1]["battery"],
            }
        )
    with (output / "summary.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)

    rows = trajectories[10.0]
    times = [row["time"] for row in rows]
    start = summary[1]["charging_observed_at"]
    fig, axes = plt.subplots(
        2,
        1,
        figsize=(9, 5.2),
        sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
        layout="constrained",
    )
    ax = axes[0]
    ax.axvspan(0, start, color="#dde8f0", label="Driving and handover")
    ax.axvspan(start, times[-1], color="#e0f1ec", label="Charging and completion")
    ax.plot(times, [r["battery"] for r in rows], color=colors[10.0], lw=2.5)
    ax.axhline(30, color="#7b5367", ls="--", lw=1, label="Charging threshold: 30")
    ax.set(ylabel="Energy (model units)", ylim=(0, 110), title="One drive-and-charge cycle")
    ax.legend(loc="upper left", fontsize=9)
    axes[1].step(times, [r["charging"] for r in rows], where="post", color=colors[10.0])
    axes[1].set(xlabel="Simulation time (model units)", ylabel="Charging", yticks=[0, 1])
    for ax in axes:
        ax.grid(axis="y", alpha=0.2)
    fig.savefig(output / "battery-cycle.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.3), layout="constrained")
    for rate, rows in trajectories.items():
        ax.plot(
            [r["time"] for r in rows],
            [r["battery"] for r in rows],
            color=colors[rate],
            lw=2.5,
            label=f"Charging rate {rate:g}",
        )
        ax.plot(rows[-1]["time"], rows[-1]["battery"], "o", color=colors[rate])
    ax.axhline(30, color="#7b5367", ls="--", lw=1)
    ax.set(
        xlabel="Simulation time (model units)",
        ylabel="Energy (model units)",
        title="Same driving demand, two charging rates",
        ylim=(0, 110),
    )
    ax.legend(loc="lower right")
    ax.grid(alpha=0.2)
    fig.savefig(output / "battery-comparison.png", dpi=180)
    plt.close(fig)

    # A conceptual phase diagram; the executable net uses one shared idle place.
    fig, ax = plt.subplots(figsize=(10, 2.4), layout="constrained")
    ax.set(xlim=(0, 10), ylim=(0, 2.4))
    ax.axis("off")
    labels = [
        "Drive\nEnergy decreases",
        "Begin charging\nEnergy at or below 30",
        "Recharge\nEnergy increases",
        "Charge complete\nEnergy reaches 100",
    ]
    for i in range(3):
        ax.annotate(
            "",
            xy=(2.5 * (i + 1) + 0.04, 1.2),
            xytext=(2.5 * i + 2.21, 1.2),
            arrowprops={
                "arrowstyle": "-|>",
                "color": "#355564",
                "lw": 1.5,
                "mutation_scale": 13,
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )
    for i, label in enumerate(labels):
        x = i * 2.5 + 0.1
        ax.add_patch(
            FancyBboxPatch(
                (x, 0.65),
                2.05,
                1.1,
                boxstyle="round,pad=0.04",
                facecolor="#e9f2f2",
                edgecolor="#087e83",
            )
        )
        ax.text(x + 1.025, 1.2, f"{i + 1}. {label}", ha="center", va="center", fontsize=9)
    ax.text(5, 2.1, "First cycle: conceptual phases", ha="center", weight="bold", fontsize=13)
    ax.text(
        5,
        0.2,
        "Charger access is assumed; travel to the charger is not modelled.",
        ha="center",
        fontsize=10,
    )
    fig.savefig(output / "battery-phases.svg")
    plt.close(fig)
    for row in summary:
        print(
            f"Charging rate {row['charging_rate']:g}: "
            f"cycle complete at {row['cycle_completed_at']:.1f}, "
            f"minimum energy {row['minimum_battery']:.1f}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("generated/battery-tutorial"))
    parser.add_argument("--model", type=Path, default=MODEL)
    args = parser.parse_args()
    generate(args.output, model=args.model)
