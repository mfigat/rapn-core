from __future__ import annotations

import json
import time
from html import escape
from pathlib import Path
from typing import Any

import yaml

from rapn.mc.analysis import compute_parameter_effects
from rapn.mc.result import MonteCarloExperimentResult
from rapn.mc.statistics import compute_basic_stats, compute_grouped_stats, compute_reported_stats

MAX_RUN_ROWS = 50


def _yaml_safe(value: Any) -> Any:
    if isinstance(value, Path):
        return value.as_posix()

    if isinstance(value, dict):
        return {k: _yaml_safe(v) for k, v in value.items()}

    if isinstance(value, list):
        return [_yaml_safe(v) for v in value]

    return value


def _rel(path: Path, base: Path) -> str:
    try:
        return path.relative_to(base.parent).as_posix()
    except ValueError:
        return path.as_posix()


def _image_gallery(paths: list[Path], report_path: Path) -> str:
    image_paths = [p for p in paths if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".svg"}]
    if not image_paths:
        return "<p>No plots were generated yet. They are generated at the end of the Monte Carlo run.</p>"

    cards = []
    for path in image_paths:
        cards.append(
            f"""
            <figure>
                <img src="{escape(_rel(path, report_path))}" alt="{escape(path.stem)}">
                <figcaption>{escape(path.stem.replace("_", " "))}</figcaption>
            </figure>
            """
        )
    return "\n".join(cards)


def _parameter_effect_rows(result: MonteCarloExperimentResult) -> str:
    rows = []
    for row in compute_parameter_effects(result):
        rows.append(
            f"""
            <tr>
                <td>{escape(str(row["parameter"]))}</td>
                <td>{escape(str(row["value"]))}</td>
                <td>{int(row["total_runs"])}</td>
                <td>{float(row["success_rate"]):.3f}</td>
                <td>{float(row["failure_rate"]):.3f}</td>
                <td>{row["terminated_runs"]}</td>
                <td>{float(row["terminated_rate"]):.3f}</td>
                <td>{float(row["timeout_rate"]):.3f}</td>
                <td>{float(row["deadlock_rate"]):.3f}</td>
                <td>{row["unknown_runs"]}</td>
                <td>{float(row["unknown_rate"]):.3f}</td>
                <td>{float(row["mean_final_time"]):.4f}</td>
                <td>{float(row["p95_final_time"]):.4f}</td>
            </tr>
            """
        )
    return "".join(rows)


def _load_model_html(config: dict[str, Any] | None) -> str:
    if not config:
        return "<p>No configuration was provided.</p>"

    model_path = config.get("model")
    if not model_path:
        return "<p>No model path was provided in the Monte Carlo configuration.</p>"

    try:
        with open(model_path, encoding="utf-8") as f:
            model_text = f.read()
        return f"<pre>{escape(model_text)}</pre>"
    except Exception as exc:  # noqa: BLE001
        return f"<p>Could not load model file: {escape(str(exc))}</p>"


def _reported_values_rows(result: MonteCarloExperimentResult) -> str:
    keys = set()
    for r in result.runs:
        keys.update(getattr(r, "reported_values", {}).keys())

    rows = []
    for key in sorted(keys):
        values = []
        by_status = {}

        for r in result.runs:
            value = getattr(r, "reported_values", {}).get(key)
            try:
                value = float(value)
            except (TypeError, ValueError):
                continue

            values.append(value)
            by_status.setdefault(r.status, []).append(value)

        if not values:
            continue

        status_means = ", ".join(
            f"{escape(status)}={sum(vals) / len(vals):.3f}"
            for status, vals in sorted(by_status.items())
            if vals
        )

        rows.append(
            f"""
            <tr>
                <td>{escape(str(key))}</td>
                <td>{sum(values) / len(values):.3f}</td>
                <td>{min(values):.3f}</td>
                <td>{max(values):.3f}</td>
                <td>{escape(status_means)}</td>
            </tr>
            """
        )

    if not rows:
        return """
        <p>No reported values were configured or no numeric reported values were found.</p>
        """

    return f"""
    <div class="table-wrapper">
    <table>
        <tr>
            <th>Reported value</th>
            <th>Mean</th>
            <th>Min</th>
            <th>Max</th>
            <th>Mean by status</th>
        </tr>
        {"".join(rows)}
    </table>
    </div>
    """


def _fmt(value):
    return "N/A" if value is None else f"{value:.4f}"


def _numeric_metrics_html(result):
    rows = []
    for row in compute_reported_stats(result):
        cells = [
            escape(str(row["parameters"])),
            escape(str(row["metric"])),
            str(row["n"]),
            str(row["missing_runs"]),
        ]
        cells += [_fmt(row[k]) for k in ["mean", "sample_std", "median", "p05", "p95"]]
        rows.append("<tr>" + "".join("<td>" + c + "</td>" for c in cells) + "</tr>")
    return (
        '<div class="table-wrapper"><table><tr><th>Parameters</th><th>Metric</th><th>N</th>'
        "<th>Missing</th><th>Mean</th><th>Sample SD</th><th>Median</th><th>P05</th><th>P95</th></tr>"
        + "".join(rows)
        + "</table></div>"
    )


def generate_html_report(
    result: MonteCarloExperimentResult,
    path: Path,
    *,
    artifacts: list[Path] | None = None,
    config: dict[str, Any] | None = None,
    live_refresh_seconds: int | None = None,
    completed_runs: int | None = None,
    total_runs: int | None = None,
) -> None:
    reported_keys_json = json.dumps(
        sorted({k for r in result.runs for k in r.reported_values})
    ).replace("<", "\\u003c")
    unknown_statuses = sorted(
        {r.status for r in result.runs}
        - {"completed", "failed", "terminated", "timeout", "deadlock"}
    )
    unknown_options = "".join(
        f'<option value="{escape(status)}">{escape(status)}</option>' for status in unknown_statuses
    )
    stats = compute_basic_stats(result)
    unknown_note = (
        f"<p><b>Unknown status records: {stats['unknown_runs']} ({stats['unknown_rate']:.4f}).</b> These retain their original status in the raw exports and are not classified as mission failures.</p>"
        if stats["unknown_runs"]
        else ""
    )
    groups = compute_grouped_stats(result)
    artifacts = artifacts or []

    model_html = _load_model_html(config)

    reported_values_html = _reported_values_rows(result)

    rows_html = []
    max_run_rows = MAX_RUN_ROWS

    reported_keys = sorted(
        {key for r in result.runs for key in getattr(r, "reported_values", {}).keys()}
    )

    for r in result.runs[:max_run_rows]:
        params = ", ".join(f"{escape(str(k))}={escape(str(v))}" for k, v in r.parameters.items())
        rows_html.append(
            f"""
            <tr>
                <td>{r.run_id}</td>
                <td>{escape(str(r.seed))}</td>
                <td><span class="status status-{escape(r.status)}">{escape(r.status)}</span></td>
                <td>{escape(r.termination_reason)}</td>
                <td>{r.executed_steps}</td>
                <td>{r.final_time:.4f}</td>
                <td>{r.wall_time:.6f}</td>
                <td>{params}</td>
                {"".join(f"<td>{escape(str(getattr(r, 'reported_values', {}).get(k, '')))}</td>" for k in reported_keys)}
            </tr>
            """
        )

    group_rows_html = []
    parameter_keys = {k for r in result.runs for k in r.parameters}
    for row in groups:
        params = ", ".join(
            f"{escape(str(k))}={escape(str(v))}" for k, v in row.items() if k in parameter_keys
        )
        group_rows_html.append(
            f"""
            <tr>
                <td>{params}</td>
                <td>{row.get("total_runs", 0)}</td>
                <td>{_fmt(row["success_ci95_low"])} &ndash; {_fmt(row["success_ci95_high"])}</td>
                <td>{_fmt(row["mean_successful_final_time"])}</td>
                <td>{_fmt(row["median_wall_time"])}</td>
                <td>{_fmt(row["p95_wall_time"])}</td>
                <td>{float(row.get("success_rate", 0.0)):.3f}</td>
                <td>{float(row.get("failure_rate", 0.0)):.3f}</td>
                <td>{row["terminated_runs"]}</td>
                <td>{float(row["terminated_rate"]):.3f}</td>
                <td>{float(row["timeout_rate"]):.3f}</td>
                <td>{float(row["deadlock_rate"]):.3f}</td>
                <td>{row["unknown_runs"]}</td>
                <td>{float(row["unknown_rate"]):.3f}</td>
                <td>{float(row.get("mean_final_time", 0.0)):.4f}</td>
                <td>{float(row.get("p95_final_time", 0.0)):.4f}</td>
            </tr>
            """
        )

    config_html = ""
    if config:
        config_text = yaml.safe_dump(
            _yaml_safe(config),
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
        )
        config_html = f"<pre>{escape(config_text)}</pre>"

    truncated_note = ""
    if len(result.runs) > max_run_rows:
        truncated_note = (
            f"<p>Showing first {max_run_rows} of {len(result.runs)} runs in preview. "
            "Use the full-data loader below to filter all runs from summary.json.</p>"
        )

    refresh_html = ""
    if live_refresh_seconds is not None:
        refresh_html = f'<meta http-equiv="refresh" content="{int(live_refresh_seconds)}">'

    last_update_html = f"<p><b>Last update:</b> {time.strftime('%H:%M:%S')}</p>"

    progress_html = ""
    if completed_runs is not None and total_runs is not None and total_runs > 0:
        progress = min(100.0, max(0.0, 100.0 * completed_runs / total_runs))
        progress_html = f"""
        <div class="progress-block">
            <div><b>Progress:</b> {completed_runs}/{total_runs} runs ({progress:.1f}%)</div>
            <div class="progress-bar">
                <div class="progress-fill" style="width: {progress:.1f}%"></div>
            </div>
        </div>
        """

    html = f"""
    <!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>RAPN Monte Carlo Report</title>
        {refresh_html}
        <style>
            body {{ font-family: Arial, sans-serif; margin: 2rem; color: #222; }}
            h1, h2 {{ margin-top: 1.6rem; }}
            table {{ border-collapse: collapse; width: 100%; margin-top: 1rem; font-size: 0.92rem; }}
            th, td {{ border: 1px solid #ddd; padding: 0.35rem 0.5rem; text-align: left; vertical-align: top; }}
            th {{ background: #f3f3f3; position: sticky; top: 0; }}
            code {{ background: #f6f6f6; padding: 0.1rem 0.25rem; border-radius: 0.25rem; }}
            button {{ padding: 0.4rem 0.7rem; border: 1px solid #bbb; border-radius: 0.35rem; background: #f8f8f8; cursor: pointer; }}
            button:hover {{ background: #eee; }}
            .metrics {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 0.8rem; }}
            .metric {{ padding: 0.9rem; border: 1px solid #ddd; border-radius: 0.7rem; background: #fafafa; }}
            .metric b {{ display: block; color: #555; font-size: 0.85rem; margin-bottom: 0.25rem; }}
            .metric span {{ font-size: 1.35rem; }}
            .gallery {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 360px), 1fr)); gap: 1rem; }}
            figure {{ margin: 0; border: 1px solid #ddd; padding: 0.75rem; border-radius: 0.7rem; background: #fff; }}
            figure img {{ width: 100%; height: auto; cursor: zoom-in; transition: transform 0.15s ease; }}
            figure img:hover {{ transform: scale(1.02); }}
            figcaption {{ margin-top: 0.35rem; color: #555; font-size: 0.9rem; }}
            pre {{ background: #f6f6f6; padding: 1rem; overflow: auto; }}
            .status-completed {{ color: #0a6b2d; font-weight: bold; }}
            .status-failed {{ color: #9b1c1c; font-weight: bold; }}
            .status-timeout, .status-terminated {{ color: #8a5a00; font-weight: bold; }}
            .lightbox {{
                display: none;
                position: fixed;
                z-index: 9999;
                inset: 0;
                background: rgba(0, 0, 0, 0.85);
                align-items: center;
                justify-content: center;
                padding: 2rem;
            }}
            .lightbox img {{
                max-width: 95vw;
                max-height: 90vh;
                width: auto;
                height: auto;
                background: white;
            }}
            .lightbox.active {{ display: flex; }}
            .lightbox-close {{
                position: fixed;
                top: 1rem;
                right: 1.5rem;
                color: white;
                font-size: 2rem;
                cursor: pointer;
            }}
            .progress-block {{ margin: 1rem 0; max-width: 600px; }}
            .progress-bar {{
                width: 100%;
                height: 18px;
                background: #eee;
                border-radius: 999px;
                overflow: hidden;
                border: 1px solid #ddd;
                margin-top: 0.35rem;
            }}
            .progress-fill {{
                height: 100%;
                background: #4a90e2;
                transition: width 0.3s ease;
            }}
            .filters {{
                display: flex;
                gap: 1rem;
                align-items: center;
                margin: 0.75rem 0;
                flex-wrap: wrap;
            }}
            .filters input,
            .filters select {{
                padding: 0.35rem 0.5rem;
                border: 1px solid #ccc;
                border-radius: 0.35rem;
            }}
            .note {{ color: #555; font-size: 0.92rem; }}
            .table-wrapper {{ overflow-x: auto; }}
            @media (max-width: 600px) {{ body {{ margin: 1rem; }} }}

            #full-runs-table th {{
                cursor: pointer;
                user-select: none;
            }}

            #full-runs-table th:hover {{
                background: #e8e8e8;
            }}
        </style>
    </head>
    <body>
        <h1>RAPN Monte Carlo Report</h1>
        {last_update_html}
        {progress_html}

        <h2>Summary</h2>
        {unknown_note}
        <div class="metrics">
            <div class="metric"><b>Total runs</b><span>{stats["total_runs"]}</span></div>
            <div class="metric"><b>Success rate</b><span>{stats["success_rate"]:.3f}</span></div>
            <div class="metric"><b>Failure rate</b><span>{stats["failure_rate"]:.3f}</span></div>
            <div class="metric"><b>Timeout rate</b><span>{stats["timeout_rate"]:.3f}</span></div>
            <div class="metric"><b>Terminated runs / rate</b><span>{stats["terminated_runs"]} / {stats["terminated_rate"]:.3f}</span></div>
            <div class="metric"><b>Deadlock rate</b><span>{stats["deadlock_rate"]:.3f}</span></div>
            <div class="metric"><b>Mean final time</b><span>{stats["mean_final_time"]:.4f}</span></div>
            <div class="metric"><b>P95 final time</b><span>{stats["p95_final_time"]:.4f}</span></div>
        </div>

        <p><code>terminated</code> means normal execution stopped without success or failure.
        It is not automatically a blocked mission. Model and resource integration errors abort the experiment; they are not mission outcomes.</p>
        <p>Rates pooled across configurations are descriptive. Pointwise Wilson 95% intervals
        below apply to repeated runs of each exact configuration, assuming independent trials.
        Ten runs are an execution check, not evidence of precise estimates. P95 is a percentile, not a confidence interval.
        Final time is simulated termination time, including failures and timeouts; successful time uses completed runs only.
        Wall time measures elapsed seconds per worker run, including model loading. Its sum is neither CPU time nor campaign elapsed time.</p>
        <h2>Computational cost</h2>
        <p>Mean worker wall time: {_fmt(stats["mean_wall_time"])} s;
        median: {_fmt(stats["median_wall_time"])} s; P95: {_fmt(stats["p95_wall_time"])} s.</p>
        <pre>{escape(str(result.metadata))}</pre>
        <h2>Mission Metrics</h2>
        {reported_values_html}

        <h2>Plots</h2>
        <div class="gallery">
            {_image_gallery(artifacts, path)}
        </div>

        <h2>Parameter effects</h2>
        <div class="table-wrapper">
        <table>
            <tr><th>Parameter</th><th>Value</th><th>Runs</th><th>Success rate</th><th>Failure rate</th><th>Terminated runs</th><th>Terminated rate</th><th>Timeout rate</th><th>Deadlock rate</th><th>Unknown runs</th><th>Unknown rate</th><th>Mean final time</th><th>P95 final time</th></tr>
            {_parameter_effect_rows(result)}
        </table>
        </div>

        <h2>Numeric metrics by configuration</h2>
        {_numeric_metrics_html(result)}

        <h2>Grouped results</h2>
        <div class="table-wrapper">
        <table>
            <tr><th>Parameters</th><th>Runs</th><th>Success 95% CI</th><th>Mean successful time</th><th>Median wall time (s)</th><th>P95 wall time (s)</th><th>Success rate</th><th>Failure rate</th><th>Terminated runs</th><th>Terminated rate</th><th>Timeout rate</th><th>Deadlock rate</th><th>Unknown runs</th><th>Unknown rate</th><th>Mean final time</th><th>P95 final time</th></tr>
            {"".join(group_rows_html)}
        </table>
        </div>

        <h2>Runs preview</h2>
        {truncated_note}

        <div class="filters">
            <label>Status:
                <select id="status-filter" onchange="filterRuns()">
                    <option value="">all</option>
                    <option value="completed">completed</option>
                    <option value="failed">failed</option>
                    <option value="timeout">timeout</option>
                    <option value="terminated">terminated</option>
                    <option value="deadlock">deadlock</option>
                    {unknown_options}
                </select>
            </label>

            <label>Search:
                <input id="run-search" type="text" oninput="filterRuns()" placeholder="parameter, reason, seed...">
            </label>

            <button onclick="loadFullRuns()">Load full runs from summary.json</button>
            <span id="full-runs-info" class="note"></span>
        </div>

        <div id="preview-runs-block" class="table-wrapper">
        <table id="runs-table">
            <tr>
                <th>Run ID</th><th>Seed</th><th>Status</th><th>Reason</th>
                <th>Steps</th><th>Final time</th><th>Wall time</th><th>Parameters</th>
                {"".join(f"<th>{escape(k)}</th>" for k in reported_keys)}
            </tr>
            {"".join(rows_html)}
        </table>
        </div>

        <button onclick="toggleFullRuns()">Show / Hide</button>
        <div id="full-runs-block" style="display:none;">
            <div id="full-runs-container">

            <p class="note">
                Click <b>Load full runs from summary.json</b> to load and filter all runs.
                If the browser blocks loading local JSON files, serve the output directory with:
            </p>
            <pre>cd mc_results
python3 -m http.server 8000</pre>
            <p class="note">Then open <code>http://localhost:8000/report.html</code>.</p>
            </div>
        </div>  

        <h2>Configuration</h2>
        {config_html}

        <h2>Model (RAPN YAML)</h2>
        <button onclick="toggleModel()">Show / Hide</button>
        <div id="model-block" style="display:none;">
            {model_html}
        </div>

        <div id="lightbox" class="lightbox">
            <span class="lightbox-close">&times;</span>
            <img id="lightbox-img" src="" alt="">
        </div>

        <script>

        let fullRunsSortKey = null;
        let fullRunsSortAsc = true;

        function getRunValue(run, key) {{
            if (key === "params") return paramsToText(run.parameters);
            if (key.startsWith("report:")) return (run.reported_values || {{}})[key.slice(7)];
            return run[key];
        }}

        function sortFullRuns(runs) {{
            if (!fullRunsSortKey) return runs;

            return [...runs].sort((a, b) => {{
                const av = getRunValue(a, fullRunsSortKey);
                const bv = getRunValue(b, fullRunsSortKey);

                const an = Number(av);
                const bn = Number(bv);

                let cmp;
                if (Number.isFinite(an) && Number.isFinite(bn)) {{
                    cmp = an - bn;
                }} else {{
                    cmp = String(av ?? "").localeCompare(String(bv ?? ""));
                }}

                return fullRunsSortAsc ? cmp : -cmp;
            }});
        }}

        function setFullRunsSort(key) {{
            if (fullRunsSortKey === key) {{
                fullRunsSortAsc = !fullRunsSortAsc;
            }} else {{
                fullRunsSortKey = key;
                fullRunsSortAsc = true;
            }}
            fullRunsPage = 0;
            renderFullRuns();
        }}

        function toggleFullRuns() {{
            const el = document.getElementById("full-runs-block");
            el.style.display = el.style.display === "none" ? "block" : "none";
        }}

        function toggleModel() {{
            const el = document.getElementById("model-block");
            el.style.display = el.style.display === "none" ? "block" : "none";
        }}

        document.querySelectorAll(".gallery img").forEach(img => {{
            img.addEventListener("click", () => {{
                const lightbox = document.getElementById("lightbox");
                const lightboxImg = document.getElementById("lightbox-img");
                lightboxImg.src = img.src;
                lightboxImg.alt = img.alt;
                lightbox.classList.add("active");
            }});
        }});

        document.querySelector(".lightbox-close").addEventListener("click", () => {{
            document.getElementById("lightbox").classList.remove("active");
        }});

        document.getElementById("lightbox").addEventListener("click", event => {{
            if (event.target.id === "lightbox") {{
                event.currentTarget.classList.remove("active");
            }}
        }});

        document.addEventListener("keydown", event => {{
            if (event.key === "Escape") {{
                document.getElementById("lightbox").classList.remove("active");
            }}
        }});
        </script>

        <script>
        const reportedKeys = {reported_keys_json};
        let fullRuns = [];
        let fullRunsLoaded = false;
        let fullRunsPage = 0;
        const pageSize = 500;

        function paramsToText(parameters) {{
            if (!parameters) return "";
            return Object.entries(parameters)
                .map(([k, v]) => k + "=" + v)
                .join(", ");
        }}

        function escapeHtml(value) {{
            return String(value ?? "")
                .replaceAll("&", "&amp;")
                .replaceAll("<", "&lt;")
                .replaceAll(">", "&gt;")
                .replaceAll('"', "&quot;")
                .replaceAll("'", "&#039;");
        }}

        function normalizeRunsPayload(payload) {{
            if (Array.isArray(payload)) {{
                return payload;
            }}
            if (payload && Array.isArray(payload.runs)) {{
                return payload.runs;
            }}
            if (payload && Array.isArray(payload.results)) {{
                return payload.results;
            }}
            return [];
        }}

        function runMatchesFilters(run) {{
            const statusFilter = document.getElementById("status-filter").value.toLowerCase();
            const searchText = document.getElementById("run-search").value.toLowerCase();

            const status = String(run.status || "").toLowerCase();
            const jsonText = JSON.stringify(run).toLowerCase();
            const paramsText = paramsToText(run.parameters).toLowerCase();
            const text = jsonText + " " + paramsText;

            const statusOk = !statusFilter || status === statusFilter;
            const searchOk = !searchText || text.includes(searchText);

            return statusOk && searchOk;
        }}

        function renderFullRuns() {{
            const container = document.getElementById("full-runs-container");
            const info = document.getElementById("full-runs-info");
            const filtered = fullRuns.filter(runMatchesFilters);
            const sorted = sortFullRuns(filtered);
            const pages = Math.max(1, Math.ceil(sorted.length / pageSize));
            fullRunsPage = Math.min(fullRunsPage, pages - 1);
            const visible = sorted.slice(fullRunsPage * pageSize, (fullRunsPage + 1) * pageSize);

            info.innerText = ` Loaded ${{fullRuns.length}} runs, matching ${{filtered.length}}, showing ${{visible.length}}, page ${{fullRunsPage + 1}} of ${{pages}}.`;

            let html = `
                <div class="table-wrapper">
                <table id="full-runs-table">
                    <tr>
                        <th onclick="setFullRunsSort('run_id')">Run ID</th>
                        <th onclick="setFullRunsSort('seed')">Seed</th>
                        <th onclick="setFullRunsSort('status')">Status</th>
                        <th onclick="setFullRunsSort('termination_reason')">Reason</th>
                        <th onclick="setFullRunsSort('executed_steps')">Steps</th>
                        <th onclick="setFullRunsSort('final_time')">Final time</th>
                        <th onclick="setFullRunsSort('wall_time')">Wall time</th>
                        <th onclick="setFullRunsSort('params')">Parameters</th>
                        ${{reportedKeys.map((key, i) => `<th onclick="setFullRunsSort('report:' + reportedKeys[${{i}}])">${{escapeHtml(key)}}</th>`).join("")}}
                    </tr>
            `;

            visible.forEach(r => {{
                const params = paramsToText(r.parameters);

                const finalTime = Number(r.final_time ?? 0);
                const wallTime = Number(r.wall_time ?? 0);

                html += `
                    <tr>
                        <td>${{escapeHtml(r.run_id)}}</td>
                        <td>${{escapeHtml(r.seed ?? "")}}</td>
                        <td><span class="status status-${{escapeHtml(r.status)}}">${{escapeHtml(r.status)}}</span></td>
                        <td>${{escapeHtml(r.termination_reason ?? "")}}</td>
                        <td>${{escapeHtml(r.executed_steps ?? "")}}</td>
                        <td>${{Number.isFinite(finalTime) ? finalTime.toFixed(4) : ""}}</td>
                        <td>${{Number.isFinite(wallTime) ? wallTime.toFixed(6) : ""}}</td>
                        <td>${{escapeHtml(params)}}</td>
                        ${{reportedKeys.map(key => `<td>${{escapeHtml((r.reported_values || {{}})[key])}}</td>`).join("")}}
                    </tr>
                `;
            }});

            html += "</table></div>";
            html += `<p><button onclick="fullRunsPage--; renderFullRuns()" ${{fullRunsPage === 0 ? "disabled" : ""}}>Previous page</button>
            <button onclick="fullRunsPage++; renderFullRuns()" ${{fullRunsPage + 1 >= pages ? "disabled" : ""}}>Next page</button></p>`;
            container.innerHTML = html;
        }}

        async function loadFullRuns() {{
            const container = document.getElementById("full-runs-container");
            const info = document.getElementById("full-runs-info");

            container.innerHTML = "<p>Loading summary.json...</p>";

            try {{
                const response = await fetch("summary.json");
                if (!response.ok) {{
                    throw new Error(`HTTP ${{response.status}}`);
                }}

                const payload = await response.json();
                fullRuns = normalizeRunsPayload(payload);
                fullRunsLoaded = true;
                renderFullRuns();
                document.getElementById("full-runs-block").style.display = "block";
                
                const previewBlock = document.getElementById("preview-runs-block");
                if (previewBlock) {{
                    previewBlock.style.display = "none";
                }}

            }} catch (error) {{
                container.innerHTML = `
                    <p><b>Could not load summary.json.</b></p>
                    <p>If you opened report.html directly as a local file, your browser may block fetch().</p>
                    <p>Run a local server in the output directory:</p>
                    <pre>cd mc_results
python3 -m http.server 8000</pre>
                    <p>Then open: <code>http://localhost:8000/report.html</code></p>
                    <p>Error: ${{escapeHtml(error)}}</p>
                `;
                document.getElementById("full-runs-block").style.display = "block";
                info.innerText = "Loading failed; see instructions below.";
            }}
        }}

        function filterRuns() {{
            const statusFilter = document.getElementById("status-filter").value.toLowerCase();
            const searchText = document.getElementById("run-search").value.toLowerCase();

            const previewTable = document.getElementById("runs-table");
            if (previewTable) {{
                const previewRows = previewTable.querySelectorAll("tr");

                previewRows.forEach((row, index) => {{
                    if (index === 0) return;

                    const text = row.innerText.toLowerCase();
                    const statusCell = row.querySelector(".status");
                    const status = statusCell ? statusCell.innerText.toLowerCase() : "";

                    const statusOk = !statusFilter || status === statusFilter;
                    const searchOk = !searchText || text.includes(searchText);

                    row.style.display = statusOk && searchOk ? "" : "none";
                }});
            }}

            if (fullRunsLoaded) {{
                fullRunsPage = 0;
                renderFullRuns();
            }}
        }}
        </script>
        
    </body>
    </html>
    """

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
