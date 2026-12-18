"""Portable campaign overview; all data remain in the existing CSV/JSON exports."""

from __future__ import annotations

import os
from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import quote


def generate_campaign_html(rows: list[dict[str, Any]], path: Path) -> None:
    columns = [
        ("scenario", "Scenario"),
        ("total_runs", "Runs"),
        ("success_rate", "Completed rate"),
        ("failure_rate", "Failed rate"),
        ("terminated_rate", "Terminated rate"),
        ("timeout_rate", "Timeout rate"),
        ("deadlock_rate", "Deadlock rate"),
        ("unknown_rate", "Unknown rate"),
        ("mean_final_time", "Mean final time"),
        ("p95_final_time", "P95 final time"),
    ]
    body = []
    for row in rows:
        cells = []
        for key, _ in columns:
            value = row.get(key, "")
            value = f"{value:.4f}" if isinstance(value, float) else str(value)
            if key == "scenario":
                report = Path(row["output_dir"]) / "report.html"
                if report.is_file():
                    href = quote(os.path.relpath(report.resolve(), path.parent.resolve()))
                    value = f'<a href="{escape(href, quote=True)}">{escape(value)}</a>'
                else:
                    value = escape(value) + " (detail report not generated)"
            else:
                value = escape(value)
            cells.append(f"<td>{value}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    empty = "<p>No scenarios were run.</p>" if not rows else ""
    headings = "".join(f"<th>{label}</th>" for _, label in columns)
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RAPN campaign comparison</title><style>
body {{font-family:system-ui,sans-serif;margin:2rem;color:#222;max-width:1400px}}
table {{border-collapse:collapse;width:100%}} th,td {{padding:.7rem;border:1px solid #ddd;text-align:left}}
th {{background:#edf3f8}} .table-wrapper {{overflow-x:auto}} a {{color:#075b9c}}
input {{padding:.6rem;margin-bottom:1rem}} @media(max-width:600px) {{body {{margin:1rem}}}}
</style></head><body><h1>RAPN campaign comparison</h1>
<p>Each row summarizes one scenario. Rates use all runs in that scenario; configurations may differ.
Terminated means execution stopped without success or failure, and does not by itself mean blocked.
Model and resource integration errors abort execution instead of becoming mission outcomes.</p>
<p><a href="campaign_summary.csv">Download CSV</a> · <a href="campaign_summary.json">Download JSON</a></p>
<label>Find scenario <input id="search" type="search" oninput="filterScenarios()"></label>
{empty}<div class="table-wrapper"><table><thead><tr>{headings}</tr></thead>
<tbody>{"".join(body)}</tbody></table></div>
<p>Open a scenario name for its detailed report when available. Counts for every outcome are included in CSV and JSON.
P95 is a percentile of termination time, including unsuccessful runs, not a confidence interval.</p>
<script>function filterScenarios() {{const term = document.getElementById('search').value.toLowerCase();
document.querySelectorAll('tbody tr').forEach(row => {{row.hidden = !row.cells[0].textContent.toLowerCase().includes(term);}});}}</script>
</body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")
