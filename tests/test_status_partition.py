"""Outcome exports must account for the original records without reclassification."""

import csv
import json
import re
from collections import Counter

import pytest

from rapn.campaign.runner import _summary_row, save_campaign_summary
from rapn.mc.analysis import compute_parameter_effects, save_parameter_effects_csv
from rapn.mc.html_report import generate_html_report
from rapn.mc.result import MonteCarloExperimentResult, MonteCarloRunResult
from rapn.mc.statistics import compute_basic_stats, compute_grouped_stats
from rapn.mc.writers import (
    save_grouped_stats_csv,
    save_stats_json,
    save_summary_csv,
    save_summary_json,
)

COUNTS = {"completed": 786, "failed": 355, "terminated": 859, "timeout": 0, "deadlock": 0}
RATES = {
    "completed": "success",
    "failed": "failure",
    "terminated": "terminated",
    "timeout": "timeout",
    "deadlock": "deadlock",
}


def records(counts):
    runs = []
    for status, count in counts.items():
        for _ in range(count):
            runs.append(
                MonteCarloRunResult(
                    len(runs),
                    len(runs),
                    status,
                    "fixture",
                    10,
                    2,
                    1.0,
                    0.01,
                    {"budget": 18},
                    {"energy": 2},
                )
            )
    return MonteCarloExperimentResult(runs)


def assert_partition(row, counts):
    total = sum(counts.values())
    assert row["total_runs"] == total
    assert sum(row[f"{status}_runs"] for status in RATES) == total
    for status, prefix in RATES.items():
        assert row[f"{status}_runs"] == counts.get(status, 0)
        assert row[f"{prefix}_rate"] == pytest.approx(counts.get(status, 0) / total if total else 0)
    assert sum(row[f"{prefix}_rate"] for prefix in RATES.values()) == pytest.approx(
        1 if total else 0
    )


@pytest.mark.parametrize("counts", [COUNTS, dict.fromkeys(RATES, 1), {"terminated": 3}, {}])
def test_status_partition_in_all_aggregates(counts):
    result = records(counts)
    assert_partition(compute_basic_stats(result), counts)
    for row in compute_grouped_stats(result) + compute_parameter_effects(result):
        assert_partition(row, counts)
    assert_partition(_summary_row("A", compute_basic_stats(result), "A"), counts)


def test_exports_preserve_counts_and_original_statuses(tmp_path):
    result = records(COUNTS)
    save_summary_csv(result, tmp_path / "summary.csv")
    save_summary_json(result, tmp_path / "summary.json")
    save_stats_json(result, tmp_path / "stats.json")
    save_grouped_stats_csv(result, tmp_path / "grouped.csv")
    save_parameter_effects_csv(result, tmp_path / "effects.csv")
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert Counter(row["status"] for row in summary) == Counter(
        {k: v for k, v in COUNTS.items() if v}
    )
    stats = json.loads((tmp_path / "stats.json").read_text())
    assert_partition(stats["summary"], COUNTS)
    assert_partition(stats["groups"][0], COUNTS)
    for name in ["grouped.csv", "effects.csv"]:
        row = next(csv.DictReader((tmp_path / name).open()))
        assert int(row["terminated_runs"]) == 859
        assert float(row["terminated_rate"]) == 0.4295
    generate_html_report(result, tmp_path / "report.html")
    html = (tmp_path / "report.html").read_text()
    assert "859 / 0.429" in html
    assert 'value="deadlock"' in html
    assert "reportedKeys" in html
    rows = [_summary_row("A", stats["summary"], tmp_path)]
    save_campaign_summary(rows, tmp_path)
    assert_partition(json.loads((tmp_path / "campaign_summary.json").read_text())[0], COUNTS)
    assert 'href="report.html"' in (tmp_path / "index.html").read_text()


def test_empty_campaign_and_escaped_names(tmp_path):
    save_campaign_summary([], tmp_path)
    assert "No scenarios were run" in (tmp_path / "index.html").read_text()
    row = _summary_row(
        "<script>alert(1)</script>", compute_basic_stats(records({})), tmp_path / "missing"
    )
    save_campaign_summary([row], tmp_path)
    html = (tmp_path / "index.html").read_text()
    assert "&lt;script&gt;" in html
    assert "detail report not generated" in html


def test_group_counts_follow_each_record_configuration():
    result = records({"completed": 2, "terminated": 3, "timeout": 1})
    result.runs[-1].parameters = {"budget": 0}
    groups = {row["budget"]: row for row in compute_grouped_stats(result)}
    assert_partition(groups["18"], {"completed": 2, "terminated": 3})
    assert_partition(groups["0"], {"timeout": 1})
    assert compute_basic_stats(result)["terminated_ci95_low"] is None


def test_unknown_imported_status_is_visible_without_reclassification(tmp_path):
    result = records({"completed": 1, "external-custom": 2})
    with pytest.warns(UserWarning, match="Unrecognized Monte Carlo statuses"):
        stats = compute_basic_stats(result)
    assert stats["unknown_runs"] == 2
    assert stats["unknown_rate"] == pytest.approx(2 / 3)
    assert stats["failed_runs"] == stats["terminated_runs"] == 0
    assert _summary_row("custom", stats, tmp_path)["unknown_runs"] == 2
    with pytest.warns(UserWarning, match="Unrecognized Monte Carlo statuses"):
        generate_html_report(result, tmp_path / "report.html")
    html = (tmp_path / "report.html").read_text()
    assert "Unknown status records: 2" in html
    assert 'value="external-custom"' in html
    # Both aggregate tables must expose the same complete partition as exports.
    tables = re.findall(r"<table[^>]*>(.*?)</table>", html, re.DOTALL)
    aggregates = [table for table in tables if "<th>Unknown runs</th>" in table]
    assert len(aggregates) == 2  # parameter effects and grouped results
    for table in aggregates:
        headings = re.findall(r"<th>(.*?)</th>", table)
        cells = re.findall(r"<td>(.*?)</td>", table, re.DOTALL)
        assert len(headings) == len(cells)
        row = dict(zip(headings, cells, strict=True))
        assert row["Runs"] == "3"
        assert row["Unknown runs"] == "2"
        assert row["Unknown rate"] == "0.667"
        assert sum(
            float(row[key])
            for key in (
                "Success rate",
                "Failure rate",
                "Terminated rate",
                "Timeout rate",
                "Deadlock rate",
                "Unknown rate",
            )
        ) == pytest.approx(1.0)
    save_summary_json(result, tmp_path / "summary.json")
    assert json.loads((tmp_path / "summary.json").read_text())[1]["status"] == "external-custom"
