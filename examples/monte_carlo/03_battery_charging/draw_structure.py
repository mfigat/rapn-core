"""Draw the tutorial's module structure and illustrative rate functions."""

import argparse
from pathlib import Path

import yaml


def generate(output):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.patches import FancyBboxPatch

    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "svg.fonttype": "none"})
    fig, ax = plt.subplots(figsize=(11, 6), layout="constrained")
    ax.set(xlim=(0, 11), ylim=(0, 6))
    ax.axis("off")

    def box(x, y, w, h, color):
        ax.add_patch(
            FancyBboxPatch(
                (x, y),
                w,
                h,
                boxstyle="round,pad=0.05",
                facecolor=color,
                edgecolor="#66818d",
                linewidth=1.3,
            )
        )

    box(0.15, 0.2, 10.7, 5.6, "#f6f9fa")
    ax.text(5.5, 5.4, "Robot energy system: one RAPN net", ha="center", fontsize=18, weight="bold")
    ax.text(5.5, 4.95, "net.yaml: composition, parameters and initial marking", ha="center")
    labels = [
        ("Mobility", "mobility.yaml", "drive", "Select speed\nConsume energy"),
        ("Charging", "charging.yaml", "recharge", "Calculate charging rate\nReplenish energy"),
        (
            "Control",
            "control.yaml",
            "begin_charging\ncharge_complete",
            "Switch mode\nSignal completion",
        ),
    ]
    for i, (title, filename, transitions, effect) in enumerate(labels):
        x = 0.5 + 3.5 * i
        box(x, 2.2, 3, 2.1, ["#e0f0ef", "#e8edf8", "#f1e7f1"][i])
        ax.text(x + 1.5, 3.95, title, ha="center", fontsize=15, weight="bold")
        ax.text(x + 1.5, 3.55, f"RAPN subnet: {filename}", ha="center", fontsize=10)
        ax.text(x + 1.5, 3.1, transitions, ha="center", va="center", fontsize=11)
        ax.text(x + 1.5, 2.5, effect, ha="center", va="center", fontsize=10)
        ax.annotate(
            "",
            xy=(x + 1.5, 2.14),
            xytext=(x + 1.5, 1.4),
            arrowprops={
                "arrowstyle": "<->",
                "color": "#355564",
                "lw": 1.5,
                "mutation_scale": 15,
                "shrinkA": 0,
                "shrinkB": 0,
            },
        )
        ax.text(x + 1.65, 1.78, "read / update", va="center", fontsize=9)
    box(0.5, 0.45, 10, 0.9, "#ffffff")
    ax.text(5.5, 1.08, "Shared marking", ha="center", weight="bold")
    ax.text(
        5.5,
        0.7,
        "battery: energy     charging: mode     idle: shared token     fully_recharged: completion",
        ha="center",
        fontsize=10,
    )
    fig.savefig(output / "battery-system.svg")
    fig.savefig(output / "battery-system.png", dpi=160)
    plt.close(fig)

    marking = yaml.safe_load(Path(__file__).with_name("net_extended.yaml").read_text())["marking"]
    speed = np.linspace(0, 2.5, 150)
    energy = np.linspace(0, marking["battery_max_capacity"], 150)
    consumption = marking["base_consumption"] + marking["speed_cost"] * speed**2
    charge = marking["battery_charging_rate"] * np.maximum(
        marking["minimum_charge_fraction"], 1 - energy / marking["battery_max_capacity"]
    )
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8), layout="constrained")
    axes[0].plot(speed, consumption, color="#087e83", lw=2)
    axes[0].set(xlabel="Speed (model units)", ylabel="Consumption rate", title="Driving rule")
    axes[1].plot(energy, charge, color="#4967a9", lw=2)
    axes[1].set(
        xlabel="Battery energy (model units)", ylabel="Charging rate", title="Charging rule"
    )
    for ax in axes:
        ax.grid(alpha=0.2)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(output / "battery-rate-functions.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("generated/battery-diagrams"))
    generate(parser.parse_args().output)
