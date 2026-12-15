from __future__ import annotations

from pathlib import Path

# from typing import Optional
import numpy as np
import pandas as pd
import plotly.express as px

# import plotly.io as pio
from .trace_loader import load_step_log, load_transition_execution_log


def _infer_simulation_end_time(
    csv_path: str | Path,
    df: pd.DataFrame,
) -> float:
    """
    Infer the simulation end time for plotting unfinished transitions.

    Priority:
    1. last time from step_log.csv in the same trace directory
    2. max end_time from transition_execution_log.csv
    3. max start_time from transition_execution_log.csv
    """
    csv_path = Path(csv_path)

    # Try sibling step_log.csv first
    step_log_path = csv_path.parent / "step_log.csv"
    if step_log_path.exists():
        try:
            step_df = load_step_log(step_log_path)
            if "time" in step_df.columns and step_df["time"].notna().any():
                return float(step_df["time"].dropna().max())
        except Exception:
            pass

    # Fallback: use transition log itself
    max_start = float(df["start_time"].max())

    if "end_time" in df.columns and df["end_time"].notna().any():
        return max(max_start, float(df["end_time"].dropna().max()))

    return max_start


def prepare_timeline_dataframe(
    csv_path: str | Path,
    *,
    exclude_termination: bool = True,
    include_event_types: list[str] | None = None,
    exclude_event_types: list[str] | None = None,
    include_actions: list[str] | None = None,
    exclude_actions: list[str] | None = None,
) -> pd.DataFrame:
    """
    Load transition execution log and prepare it for timeline plotting.

    Expected columns in CSV:
    - id
    - name
    - event_type
    - action_name
    - start_time
    - status

    Optional columns:
    - end_time
    - duration
    - reason
    - initial_marking
    - final_marking

    Notes:
    - Rows with start_time are eligible for plotting.
    - If end_time is missing, the bar is extended to the simulation end time.
    """
    df = load_transition_execution_log(csv_path)

    required_columns = {"id", "name", "event_type", "action_name", "start_time", "status"}
    missing = required_columns - set(df.columns)
    if missing:
        missing_str = ", ".join(sorted(missing))
        raise ValueError(f"Transition execution log is missing required columns: {missing_str}")

    # Keep rows that at least started
    df = df[df["start_time"].notna()].copy()

    if df.empty:
        raise ValueError("Timeline DataFrame is empty. No started transitions to plot.")

    # Optionally remove artificial termination entry
    if exclude_termination:
        termination_mask = (
            (df["event_type"] == "meta")
            & (df["status"] == "terminated")
            & (df["action_name"].isna())
            & (df["name"] == "Simulation Termination")
        )
        df = df[~termination_mask].copy()

    if include_event_types is not None:
        df = df[df["event_type"].isin(include_event_types)].copy()

    if exclude_event_types is not None:
        df = df[~df["event_type"].isin(exclude_event_types)].copy()

    if include_actions is not None:
        df = df[df["action_name"].isin(include_actions)].copy()

    if exclude_actions is not None:
        df = df[~df["action_name"].isin(exclude_actions)].copy()

    if df.empty:
        raise ValueError("Timeline DataFrame is empty after applying filters.")

    # Fallback display name used in color/hover
    df["action"] = df["action_name"].fillna(df["name"])

    df["is_finished"] = df["end_time"].notna() if "end_time" in df.columns else False

    df["action_display"] = np.where(df["is_finished"], df["action"], df["action"] + " (running)")

    # Determine the simulation end time for unfinished intervals
    simulation_end_time = _infer_simulation_end_time(csv_path, df)

    # If end_time is missing, extend the bar to the current simulation end time
    if "end_time" in df.columns:
        df["plot_end_time"] = df["end_time"].fillna(simulation_end_time)
    else:
        df["plot_end_time"] = simulation_end_time

    # Make sure the interval is visible
    min_visible_duration = 0.05
    df["plot_end_time"] = np.maximum(
        df["plot_end_time"].astype(float),
        df["start_time"].astype(float) + min_visible_duration,
    )

    # Ensure duration exists and is filled
    if "duration" not in df.columns:
        df["duration"] = df["plot_end_time"] - df["start_time"]
    else:
        missing_duration = df["duration"].isna()
        df.loc[missing_duration, "duration"] = (
            df.loc[missing_duration, "plot_end_time"] - df.loc[missing_duration, "start_time"]
        )

    # Create readable label
    df["label"] = df.apply(
        lambda row: (
            f"{row['action']} [{int(row['id'])}]" if pd.notna(row["id"]) else str(row["action"])
        ),
        axis=1,
    )

    # Convert simulation time to pseudo-datetime so Plotly timeline works nicely
    base_time = pd.Timestamp("2000-01-01 00:00:00")
    df["start_dt"] = base_time + pd.to_timedelta(df["start_time"], unit="s")
    df["end_dt"] = base_time + pd.to_timedelta(df["plot_end_time"], unit="s")

    # Sort so the timeline is readable
    df = df.sort_values(by=["start_time", "id"], na_position="last").reset_index(drop=True)

    return df


def build_timeline_figure(
    df: pd.DataFrame,
    *,
    title: str = "RAPN Transition Timeline",
    fixed_xrange: bool = True,
):
    """
    Build a Plotly timeline figure from a prepared DataFrame.
    """
    if df.empty:
        raise ValueError("Timeline DataFrame is empty. Nothing to plot.")

    fig = px.timeline(
        df,
        x_start="start_dt",
        x_end="end_dt",
        # y="label",        # -- use to have individual rows for each action instance
        # y="action",         # (BETTER) -- use to group by action name, but can be less readable if there are many instances of the same action
        y="action_display",  # (ALTERNATIVE) -- use to group by action name but distinguish running vs finished in the label, can be more readable if there are many instances of the same action but can be less visually tidy
        color="action",
        hover_data={
            "id": True,
            "action": True,
            "event_type": True,
            "start_time": True,
            "end_time": True if "end_time" in df.columns else False,
            "plot_end_time": False,
            "duration": True,
            "status": True,
            "reason": True if "reason" in df.columns else False,
            "name": False,
            "action_name": False,
            "start_dt": False,
            "end_dt": False,
            "label": False,
            "is_finished": True,
        },
        title=title,
    )

    # Earliest event at the top
    fig.update_yaxes(autorange="reversed")

    # Replace datetime axis label with simulation-time-oriented label
    # fig.update_xaxes(title_text="Simulation time")

    # n_labels = df["label"].nunique() # -- use if y="label"

    n_rows = df["action"].nunique()

    fig.update_layout(
        template="plotly_white",
        # height=min(1200, max(400, 40 * n_labels)), # -- use if y="label"
        height=min(1200, max(600, 40 * n_rows)),  # --
        legend_title_text="Action",
        margin=dict(l=40, r=40, t=60, b=40),
        hovermode="closest",
        # dragmode=False,
    )
    # fig.update_traces(width=0.7)

    # max_time = df["end_time"].max()
    min_time = float(df["start_time"].min())
    max_time = float(df["plot_end_time"].max())

    if max_time <= min_time:
        ticks = [min_time]
        pad = 0.1
    else:
        ticks = np.linspace(min_time, max_time, num=6)
        pad = max(0.05 * (max_time - min_time), 0.1)

    base_time = pd.Timestamp("2000-01-01 00:00:00")

    fig.update_xaxes(
        range=[
            base_time + pd.to_timedelta(min_time - pad, unit="s"),
            base_time + pd.to_timedelta(max_time + pad, unit="s"),
        ],
        tickvals=[base_time + pd.to_timedelta(t, unit="s") for t in ticks],
        ticktext=[f"{t:.2f}" for t in ticks],
        title="Simulation time [s]",
        rangeslider=dict(visible=True),
        fixedrange=fixed_xrange,
    )

    return fig


def save_timeline_outputs(
    fig,
    *,
    html_path: str | Path | None = None,
    png_path: str | Path | None = None,
) -> None:
    """
    Save timeline figure to HTML and optionally PNG.
    """
    if html_path is not None:
        # fig.write_html(str(html_path)) # default is to embed the whole Plotly JS, which can be very large - no internet is needed to view the file, but it can be unwieldy
        fig.write_html(
            str(html_path),
            include_plotlyjs="cdn",  # without embedding the whole Plotly JS in the HTML, to keep it lightweight - internet is needed to view the file, but it should be much smaller and faster to open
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


def generate_timeline_from_execution_log(
    csv_path: str | Path,
    *,
    html_path: str | Path | None = None,
    png_path: str | Path | None = None,
    exclude_termination: bool = True,
    title: str = "RAPN Transition Timeline",
):
    """
    End-to-end helper:
    1. load transition_execution_log.csv
    2. prepare DataFrame
    3. build Plotly figure
    4. optionally save HTML / PNG

    Returns:
        Plotly figure
    """
    df = prepare_timeline_dataframe(
        csv_path,
        exclude_termination=exclude_termination,
    )
    fig = build_timeline_figure(df, title=title)
    save_timeline_outputs(fig, html_path=html_path, png_path=png_path)
    return fig


def generate_timeline_for_trace_dir(
    trace_dir: str | Path,
    *,
    html_filename: str = "timeline.html",
    png_filename: str | None = "timeline.png",
    exclude_termination: bool = True,
    title: str = "RAPN Transition Timeline",
):
    """
    Generate timeline outputs directly from a trace directory.

    Expected file inside trace_dir:
    - transition_execution_log.csv
    """
    trace_path = Path(trace_dir)
    csv_path = trace_path / "transition_execution_log.csv"

    if not csv_path.exists():
        raise FileNotFoundError(f"Missing file: {csv_path}")

    html_path = trace_path / html_filename if html_filename else None
    png_path = trace_path / png_filename if png_filename else None

    return generate_timeline_from_execution_log(
        csv_path,
        html_path=html_path,
        png_path=png_path,
        exclude_termination=exclude_termination,
        title=title,
    )
