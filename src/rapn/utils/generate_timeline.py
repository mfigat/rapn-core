# File generating the timeline of the Petri net simulation - based on csv file


import os

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go


def generate_timeline_from_csv(
    csv_path: str,
    save_path: str = None,
    show: bool = True,
    generate_image: bool = True,
    generate_html: bool = True,
):

    # Load CSV
    df = pd.read_csv(csv_path)

    # Filter out rows without end time
    df = df[df["end"] != "N/A"]

    # Convert time columns to float
    df["start"] = df["start"].astype(float)
    df["end"] = df["end"].astype(float)
    df["duration"] = df["end"] - df["start"]

    # Sort by transition ID
    df = df.sort_values(by="id").reset_index(drop=True)

    # If no save_path provided, derive from csv_path
    if save_path is None:
        base_name = os.path.splitext(os.path.basename(csv_path))[0]
        save_path = os.path.join(os.path.dirname(csv_path), base_name)

    status_colors = {
        "completed": "green",
        "interrupted": "red",
        "terminated": "orange",
        # "unknown": "gray"
    }

    # --- Matplotlib timeline (PNG) ---
    if generate_image:
        fig, ax = plt.subplots(figsize=(12, 6))

        y_labels = []
        y_ticks = []

        for i, row in enumerate(df.itertuples()):
            y = i
            ax.barh(
                y,
                row.duration,
                left=row.start,
                height=0.4,
                color=status_colors.get(row.status, "gray"),
            )
            ax.text(row.start + row.duration + 0.05, y, row.transition, va="center", fontsize=8)
            y_labels.append(f"{row.transition} [{row.id}]")
            y_ticks.append(y)

        ax.set_yticks(y_ticks)
        ax.set_yticklabels(y_labels)
        ax.set_xlabel("Time [s]")
        ax.set_title("Transition Timeline")

        # Legend
        legend_patches = [
            mpatches.Patch(color=c, label=s.capitalize()) for s, c in status_colors.items()
        ]
        ax.legend(handles=legend_patches, loc="lower right")

        plt.tight_layout()
        plt.savefig(f"{save_path}.png")
        if show:
            plt.show()
        plt.close()

    # --- Plotly interactive timeline (HTML) ---
    if generate_html:
        if generate_html:
            # add transition ID to the DataFrame for better identification in the plot
            df["transition_id"] = df["transition"] + " [" + df["id"].astype(str) + "]"

            fig = go.Figure()

            for _, row in df.iterrows():
                fig.add_trace(
                    go.Bar(
                        x=[row["end"] - row["start"]],
                        y=[row["transition_id"]],
                        base=row["start"],
                        orientation="h",
                        name=row["status"],
                        marker=dict(color=status_colors.get(row["status"], "gray")),
                        hovertext=f"{row['transition']} [{row['id']}] ({row['status']})\n{row['start']:.2f}s → {row['end']:.2f}s",
                        hoverinfo="text",
                    )
                )

            fig.update_layout(
                barmode="stack",
                title="Transition Timeline",
                xaxis_title="Time [s]",
                yaxis=dict(autorange="reversed"),
                height=400 + 20 * len(df["transition"].unique()),
            )

            fig.write_html(f"{save_path}.html")
