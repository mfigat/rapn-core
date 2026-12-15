from pathlib import Path

from rapn.campaign.config import build_scenario_mc_config, load_campaign_config

EXAMPLE = Path("examples/campaign/01_architecture_comparison/campaign.yaml")


def test_campaign_paths_resolve_relative_to_campaign_file():
    campaign = load_campaign_config(EXAMPLE)

    assert campaign["name"] == "simple_architecture_comparison"
    assert campaign["output_dir"].is_absolute()
    assert len(campaign["scenarios"]) == 2
    assert all(s["model"].is_absolute() for s in campaign["scenarios"])
    assert all(s["model"].exists() for s in campaign["scenarios"])


def test_scenario_config_inherits_common_settings_and_uses_scenario_parameters():
    campaign = load_campaign_config(EXAMPLE)
    scenario = campaign["scenarios"][0]
    config = build_scenario_mc_config(campaign, scenario)

    assert config["runs"] == 5
    assert config["steps"] == 100
    assert config["seed"] == 42
    assert config["sampling"]["mode"] == "grid"
    assert config["output_dir"].name == "premium_architecture"
    assert {p["name"] for p in config["parameters"]} == {
        "mission_duration",
        "completion_reliability",
    }
