from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px

from .trace_loader import load_step_log

MAX_POINTS_FOR_MARKERS = 300


def prepare_marking_dataframe(
    csv_path: str | Path,
    *,
    include_full_marking: bool = False,
) -> pd.DataFrame:
    """
    Load step log CSV and prepare place-marking data for plotting.

    Expected columns in CSV:
    - step
    - time
    - marking

    The 'marking' column should contain a dict-like object mapping:
    place_name -> marking_value
    """
    df = load_step_log(csv_path)

    required_columns = {"time", "marking"}
    missing = required_columns - set(df.columns)
    if missing:
        missing_str = ", ".join(sorted(missing))
        raise ValueError(f"Step log is missing required columns: {missing_str}")

    rows: list[dict] = []

    for _, row in df.iterrows():
        time_value = row["time"]
        marking = row["marking"]

        if pd.isna(time_value) or marking is None:
            continue

        if not isinstance(marking, dict):
            raise ValueError("Column 'marking' must contain dictionaries after loading/parsing.")

        if include_full_marking:
            # Full marking shown in hover as place=value
            marking_text = "<br>".join(
                f"{place}={value}" for place, value in sorted(marking.items()) if value is not None
            )
        else:
            marking_text = None

        for place_name, value in marking.items():
            if value is None:
                continue

            try:
                numeric_value = float(value)
            except (TypeError, ValueError):
                continue

            rows.append(
                {
                    "time": float(time_value),
                    "place": str(place_name),
                    "value": numeric_value,
                    "marking_text": marking_text,
                }
            )

    result = pd.DataFrame(rows)

    if result.empty:
        raise ValueError("No place-marking data available for plotting.")

    result = result.sort_values(by=["place", "time"]).reset_index(drop=True)
    return result


def build_marking_figure(
    df: pd.DataFrame,
    *,
    title: str = "RAPN Place Marking Over Time",
    fixed_xrange: bool = True,
    show_full_marking: bool = False,
):
    """
    Build a Plotly figure showing place markings over time.
    """
    if df.empty:
        raise ValueError("Marking DataFrame is empty. Nothing to plot.")

    n_time_points = df["time"].nunique()
    n_places = df["place"].nunique()
    height = min(1200, max(500, 50 * n_places))

    if show_full_marking:
        fig = px.line(
            df,
            x="time",
            y="value",
            color="place",
            line_shape="hv",
            markers=n_time_points <= MAX_POINTS_FOR_MARKERS,
            custom_data=["marking_text"],
            title=title,
        )

        fig.update_traces(
            line=dict(width=1),
            marker=dict(size=5),
            hovertemplate=(
                "time=%{x:.2f}<br>"
                "place=%{fullData.name}<br>"
                "value=%{y}<br><br>"
                "marking:<br>%{customdata[0]}"
                "<extra></extra>"
            ),
        )
    else:
        fig = px.line(
            df,
            x="time",
            y="value",
            color="place",
            line_shape="hv",
            markers=n_time_points <= MAX_POINTS_FOR_MARKERS,
            hover_data={
                "time": True,
                "place": True,
                "value": True,
            },
            title=title,
        )

        fig.update_traces(
            line=dict(width=1),
            marker=dict(size=5),
        )

    fig.update_layout(
        template="plotly_white",
        height=height,
        legend_title_text="Place",
        margin=dict(l=40, r=40, t=60, b=40),
        hovermode="closest",
        dragmode=False,
    )

    min_time = float(df["time"].min())
    max_time = float(df["time"].max())

    if max_time <= min_time:
        ticks = [min_time]
        pad = 0.1
    else:
        ticks = np.linspace(min_time, max_time, num=6)
        pad = max(0.05 * (max_time - min_time), 0.1)

    fig.update_xaxes(
        range=[min_time - pad, max_time + pad],
        tickvals=ticks,
        ticktext=[f"{t:.2f}" for t in ticks],
        title="Simulation time [s]",
        rangeslider=dict(visible=True),
        fixedrange=fixed_xrange,
    )

    fig.update_yaxes(title="Marking / resource level")

    return fig


def save_marking_outputs(
    fig,
    *,
    html_path: str | Path | None = None,
    png_path: str | Path | None = None,
) -> None:
    """
    Save marking figure to HTML and optionally PNG.
    """
    if html_path is not None:
        fig.write_html(
            str(html_path),
            include_plotlyjs="cdn",
            config={
                "displayModeBar": False,
                "scrollZoom": True,
                "responsive": True,
            },
        )

    if png_path is not None:
        try:
            fig.write_image(str(png_path))
        except Exception as exc:
            print(
                "Warning: PNG export failed. "
                "Ensure Chrome is installed via: plotly_get_chrome\n"
                f"Error: {exc}"
            )


def generate_marking_from_step_log(
    csv_path: str | Path,
    *,
    html_path: str | Path | None = None,
    png_path: str | Path | None = None,
    title: str = "RAPN Place Marking Over Time",
    show_full_marking: bool = False,
):
    """
    End-to-end helper:
    1. load step_log.csv
    2. prepare DataFrame
    3. build Plotly figure
    4. optionally save HTML / PNG

    Returns:
        Plotly figure
    """
    df = prepare_marking_dataframe(csv_path, include_full_marking=show_full_marking)
    fig = build_marking_figure(df, title=title, show_full_marking=show_full_marking)
    save_marking_outputs(fig, html_path=html_path, png_path=png_path)
    return fig


def generate_marking_for_trace_dir(
    trace_dir: str | Path,
    *,
    html_filename: str = "marking.html",
    png_filename: str | None = "marking.png",
    title: str = "RAPN Place Marking Over Time",
    show_full_marking: bool = False,
):
    """
    Generate marking plot outputs directly from a trace directory.

    Expected file inside trace_dir:
    - step_log.csv
    """
    trace_path = Path(trace_dir)
    csv_path = trace_path / "step_log.csv"

    if not csv_path.exists():
        raise FileNotFoundError(f"Missing file: {csv_path}")

    html_path = trace_path / html_filename if html_filename else None
    png_path = trace_path / png_filename if png_filename else None

    return generate_marking_from_step_log(
        csv_path,
        html_path=html_path,
        png_path=png_path,
        title=title,
        show_full_marking=show_full_marking,
    )
