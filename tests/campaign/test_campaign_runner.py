from pathlib import Path

from rapn.campaign.config import load_campaign_config
from rapn.campaign.runner import run_campaign


def test_campaign_dry_run_expands_all_scenarios_without_writing_results(tmp_path):
    config_path = Path("examples/campaign/01_architecture_comparison/campaign.yaml")
    campaign = load_campaign_config(config_path)
    campaign["output_dir"] = tmp_path / "campaign"

    rows = run_campaign(campaign, dry_run=True)

    assert [row["scenario"] for row in rows] == [
        "premium_architecture",
        "simple_architecture",
    ]
    assert not (tmp_path / "campaign" / "campaign_summary.csv").exists()


def test_tiny_campaign_produces_aggregate_summary(tmp_path):
    config_path = Path("examples/campaign/01_architecture_comparison/campaign.yaml")
    campaign = load_campaign_config(config_path)
    campaign["output_dir"] = tmp_path / "campaign"
    campaign["runs"] = 1
    campaign["steps"] = 50
    campaign["workers"] = 1
    campaign["report"] = {"html": False, "analysis": False, "plots": False}

    rows = run_campaign(campaign)

    assert len(rows) == 2
    assert (tmp_path / "campaign" / "campaign_summary.csv").exists()
    assert (tmp_path / "campaign" / "campaign_summary.json").exists()
