from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .marking_plot import prepare_marking_dataframe
from .timeline import prepare_timeline_dataframe

BASE_TIME = pd.Timestamp("2000-01-01 00:00:00")
MAX_POINTS_FOR_MARKERS = 300


def _seconds_to_dt(values) -> list[pd.Timestamp]:
    return [(BASE_TIME + pd.to_timedelta(float(v), unit="s")).round("us") for v in values]


def _build_action_color_map(actions: list[str]) -> dict[str, str]:
    default_colors = [
        "#636efa",
        "#EF553B",
        "#00cc96",
        "#ab63fa",
        "#FFA15A",
        "#19d3f3",
        "#FF6692",
        "#B6E880",
        "#FF97FF",
        "#FECB52",
    ]
    return {action: default_colors[i % len(default_colors)] for i, action in enumerate(actions)}


def _add_timeline_traces_to_subplot(
    combined_fig,
    timeline_df: pd.DataFrame,
    *,
    row: int,
    col: int,
) -> None:
    shown_legend_actions: set[str] = set()

    actions = timeline_df["action"].drop_duplicates().tolist()
    color_map = _build_action_color_map(actions)

    for _, event_row in timeline_df.iterrows():
        action = str(event_row["action"])
        action_display = str(event_row["action_display"])

        start_time = float(event_row["start_time"])
        plot_end_time = float(event_row["plot_end_time"])
        duration_ms = max((plot_end_time - start_time) * 1000.0, 1.0)

        customdata = [
            [
                event_row["id"],
                event_row["action"],
                event_row["event_type"],
                float(event_row["start_time"]),
                event_row["end_time"] if "end_time" in timeline_df.columns else None,
                float(event_row["plot_end_time"]),
                float(event_row["duration"]),
                event_row["status"],
                event_row["reason"] if "reason" in timeline_df.columns else None,
                event_row["name"],
                event_row["action_name"] if "action_name" in timeline_df.columns else None,
                event_row["label"],
                event_row["is_finished"],
            ]
        ]

        combined_fig.add_trace(
            go.Bar(
                x=[duration_ms],
                base=[BASE_TIME + pd.to_timedelta(start_time, unit="s")],
                y=[action_display],
                orientation="h",
                name=action,
                legendgroup=action,
                showlegend=action not in shown_legend_actions,
                marker=dict(color=color_map[action]),
                customdata=customdata,
                hovertemplate=(
                    "action=%{customdata[1]}<br>"
                    "action_display=%{y}<br>"
                    "id=%{customdata[0]}<br>"
                    "event_type=%{customdata[2]}<br>"
                    "start_time=%{customdata[3]:.2f}<br>"
                    "end_time=%{customdata[4]}<br>"
                    "plot_end_time=%{customdata[5]:.2f}<br>"
                    "duration=%{customdata[6]:.2f}<br>"
                    "status=%{customdata[7]}<br>"
                    "reason=%{customdata[8]}<br>"
                    "is_finished=%{customdata[12]}"
                    "<extra></extra>"
                ),
            ),
            row=row,
            col=col,
        )

        shown_legend_actions.add(action)


def _add_marking_traces_to_subplot(
    combined_fig,
    marking_df: pd.DataFrame,
    *,
    row: int,
    col: int,
) -> None:
    for place in marking_df["place"].drop_duplicates():
        place_rows = marking_df[marking_df["place"] == place]

        has_full_marking = (
            "marking_text" in place_rows.columns and place_rows["marking_text"].notna().any()
        )

        if has_full_marking:
            customdata = np.stack(
                [
                    place_rows["place"].to_numpy(),
                    place_rows["time"].astype(float).to_numpy(),
                    place_rows["marking_text"].fillna("").to_numpy(),
                ],
                axis=-1,
            )
            hovertemplate = (
                "time=%{customdata[1]:.2f}s<br>"
                "place=%{customdata[0]}<br>"
                "value=%{y}<br><br>"
                "marking:<br>%{customdata[2]}"
                "<extra></extra>"
            )
        else:
            customdata = np.stack(
                [
                    place_rows["place"].to_numpy(),
                    place_rows["time"].astype(float).to_numpy(),
                ],
                axis=-1,
            )
            hovertemplate = (
                "time=%{customdata[1]:.2f}s<br>place=%{customdata[0]}<br>value=%{y}<extra></extra>"
            )

        combined_fig.add_trace(
            go.Scattergl(
                x=_seconds_to_dt(place_rows["time"]),
                y=place_rows["value"],
                mode="lines+markers"
                if place_rows["time"].nunique() <= MAX_POINTS_FOR_MARKERS
                else "lines",
                line=dict(shape="hv", width=1),
                marker=dict(size=5),
                name=str(place),
                legendgroup=f"place::{place}",
                customdata=customdata,
                hovertemplate=hovertemplate,
                showlegend=True,
            ),
            row=row,
            col=col,
        )


def build_combined_figure(
    timeline_df: pd.DataFrame,
    marking_df: pd.DataFrame,
    *,
    title: str = "RAPN Timeline and Marking Over Time",
    fixed_xrange: bool = True,
):
    if timeline_df.empty:
        raise ValueError("Timeline DataFrame is empty. Nothing to plot.")
    if marking_df.empty:
        raise ValueError("Marking DataFrame is empty. Nothing to plot.")

    n_actions = timeline_df["action"].nunique()
    n_places = marking_df["place"].nunique()

    timeline_height = min(900, max(420, 45 * n_actions))
    marking_height = min(900, max(420, 30 * n_places))
    total_height = timeline_height + marking_height

    total_ratio = timeline_height + marking_height
    row_heights = [
        timeline_height / total_ratio,
        marking_height / total_ratio,
    ]

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.12,
        row_heights=row_heights,
        subplot_titles=("Actions / transitions", "Marking / resources"),
    )

    _add_timeline_traces_to_subplot(fig, timeline_df, row=1, col=1)
    _add_marking_traces_to_subplot(fig, marking_df, row=2, col=1)

    min_time = min(
        float(timeline_df["start_time"].min()),
        float(marking_df["time"].min()),
    )
    max_time = max(
        float(timeline_df["plot_end_time"].max()),
        float(marking_df["time"].max()),
    )

    if max_time <= min_time:
        ticks = [min_time]
        pad = 0.1
    else:
        ticks = np.linspace(min_time, max_time, num=12)
        pad = max(0.05 * (max_time - min_time), 0.1)

    tickvals = [(BASE_TIME + pd.to_timedelta(float(t), unit="s")).round("us") for t in ticks]
    ticktext = [f"{float(t):.2f}" for t in ticks]
    x_range = [
        (BASE_TIME + pd.to_timedelta(min_time - pad, unit="s")).round("us"),
        (BASE_TIME + pd.to_timedelta(max_time + pad, unit="s")).round("us"),
    ]

    # Update layout of the figure
    fig.update_layout(
        template="plotly_white",
        title=title,
        height=total_height,
        margin=dict(l=40, r=40, t=80, b=40),
        hovermode="closest",
        barmode="overlay",
        dragmode="zoom",
        legend_title_text="Series",
        # hoverlabel=dict(
        #     bordercolor="rgba(0,0,0,0.8)",
        #     font_size=12,
        # )
    )

    fig.update_xaxes(
        range=x_range,
        tickvals=tickvals,
        ticktext=ticktext,
        title="",
        rangeslider=dict(
            visible=True,
            thickness=0.04,
            bgcolor="rgba(200,200,200,0.3)",  # light background for better visibility of handles
        ),
        fixedrange=fixed_xrange,
        row=1,
        col=1,
        type="date",
        showticklabels=True,
        showgrid=True,
        gridwidth=1,
        gridcolor="rgba(150,150,150,0.3)",
    )

    fig.update_xaxes(
        range=x_range,
        tickvals=tickvals,
        ticktext=ticktext,
        title="Simulation time [s]",
        rangeslider=dict(
            visible=False,
            thickness=0.04,
        ),
        fixedrange=fixed_xrange,
        row=2,
        col=1,
        type="date",
        showgrid=True,
        gridwidth=1,
        gridcolor="rgba(150,150,150,0.3)",
    )

    fig.update_xaxes(matches="x")

    action_order = timeline_df["action_display"].drop_duplicates().tolist()
    fig.update_yaxes(
        title="action_display",
        autorange="reversed",
        categoryorder="array",
        categoryarray=action_order,
        row=1,
        col=1,
    )
    fig.update_yaxes(
        title="Marking / resource level",
        row=2,
        col=1,
    )

    return fig


def _plotly_js_mode(mode: str):
    if mode == "cdn":
        return "cdn"
    elif mode == "embed":
        return True
    else:
        raise ValueError(f"Unknown html mode: {mode}")


def save_combined_outputs(
    fig,
    *,
    html_path: str | Path | None = None,
    png_path: str | Path | None = None,
    html_mode: str = "embed",
    html_live: bool = False,
    html_live_interval: float = 20.0,
) -> None:
    if html_path is not None:
        fig.write_html(
            str(html_path),
            include_plotlyjs=_plotly_js_mode(html_mode),
            config={
                "displayModeBar": False,
                "scrollZoom": True,
                "responsive": True,
            },
        )
        html = html_path.read_text(encoding="utf-8")

        # change cursor to default for x-axis drag handles to avoid confusion with zoom drag
        css = """
<style>
/* Use default cursor instead of Plotly resize cursors on axis hover/drag areas */
.js-plotly-plot .plotly .cursor-ew-resize,
.js-plotly-plot .plotly .ewdrag,
.js-plotly-plot .plotly .nsewdrag,
.js-plotly-plot .plotly .nsdrag {
    cursor: default !important;
}
</style>

<script>
function restylePlotlyHoverBackground() {
    document
        .querySelectorAll(".hoverlayer .hovertext path, .hoverlayer .hovertext rect")
        .forEach((el) => {
            el.style.fillOpacity = "0.3";
        });
}

<!-- Run once on initial load to set hover background opacity -->
document.addEventListener("DOMContentLoaded", function () {
    const plots = document.querySelectorAll(".js-plotly-plot");

    plots.forEach((plot) => {
        function updateVerticalLine(x) {
            Plotly.relayout(plot, {
                shapes: [{
                    type: "line",
                    x0: x,
                    x1: x,
                    y0: 0,
                    y1: 1,
                    xref: "x",
                    yref: "paper",
                    line: {
                        color: "rgba(0,0,0,0.5)",
                        width: 1,
                        dash: "dot"
                    }
                }]
            });
        }

        function removeVerticalLine() {
            Plotly.relayout(plot, { shapes: [] });
        }

        plot.addEventListener("mousemove", () => {
            requestAnimationFrame(restylePlotlyHoverBackground);
        });

        if (plot.on) {
            plot.on("plotly_hover", function (data) {
                requestAnimationFrame(restylePlotlyHoverBackground);

                if (data.points && data.points.length > 0) {
                    updateVerticalLine(data.points[0].x);
                }
            });

            plot.on("plotly_unhover", function () {
                removeVerticalLine();
            });
        }
    });
});
</script>
"""
        # Inject custom CSS and live reload script if enabled - every html_live_interval seconds, the page will automatically refresh to show the latest data (useful when regenerating the HTML file in a loop or from a live simulation)
        live_js = ""
        if html_live:
            interval_ms = int(html_live_interval * 1000)
            live_js = f"""
<script>
setInterval(() => {{
    window.location.reload();
}}, {interval_ms});
</script>
"""

        html = html.replace("</head>", css + "\n" + live_js + "\n</head>")
        html_path.write_text(html, encoding="utf-8")

    ##########################

    if png_path is not None:
        try:
            fig.write_image(str(png_path))
        except Exception as exc:
            print(
                "Warning: PNG export failed. "
                "Ensure Chrome is installed via: plotly_get_chrome\n"
                f"Error: {exc}"
            )


def inject_auto_refresh(html: str, interval_sec: int = 2) -> str:
    snippet = f"""
<script>
setInterval(() => location.reload(), {interval_sec * 1000}); 
</script>
"""
    # Inject the live-reload snippet before </body>.
    return html.replace("</body>", snippet + "\n</body>")


def generate_combined_from_logs(
    timeline_csv_path: str | Path,
    step_csv_path: str | Path,
    *,
    html_path: str | Path | None = None,
    png_path: str | Path | None = None,
    exclude_termination: bool = True,
    show_full_marking: bool = False,
    title: str = "RAPN Timeline and Marking Over Time",
    html_mode: str = "embed",
    html_live: bool = False,
    html_live_interval: float = 20.0,
):
    timeline_df = prepare_timeline_dataframe(
        timeline_csv_path,
        exclude_termination=exclude_termination,
    )
    marking_df = prepare_marking_dataframe(
        step_csv_path,
        include_full_marking=show_full_marking,
    )

    fig = build_combined_figure(
        timeline_df,
        marking_df,
        title=title,
    )
    save_combined_outputs(
        fig,
        html_path=html_path,
        png_path=png_path,
        html_mode=html_mode,
        html_live=html_live,
        html_live_interval=html_live_interval,
    )
    return fig


def generate_combined_for_trace_dir(
    trace_dir: str | Path,
    *,
    html_filename: str = "combined_trace.html",
    png_filename: str | None = None,
    exclude_termination: bool = True,
    show_full_marking: bool = False,
    title: str = "RAPN Timeline and Marking Over Time",
    html_mode: str = "embed",
    html_live: bool = False,
    html_live_interval: float = 20.0,
):
    trace_path = Path(trace_dir)
    timeline_csv_path = trace_path / "transition_execution_log.csv"
    step_csv_path = trace_path / "step_log.csv"

    if not timeline_csv_path.exists():
        raise FileNotFoundError(f"Missing file: {timeline_csv_path}")
    if not step_csv_path.exists():
        raise FileNotFoundError(f"Missing file: {step_csv_path}")

    html_path = trace_path / html_filename if html_filename else None
    png_path = trace_path / png_filename if png_filename else None

    return generate_combined_from_logs(
        timeline_csv_path,
        step_csv_path,
        html_path=html_path,
        png_path=png_path,
        exclude_termination=exclude_termination,
        show_full_marking=show_full_marking,
        title=title,
        html_mode=html_mode,
        html_live=html_live,
        html_live_interval=html_live_interval,
    )
