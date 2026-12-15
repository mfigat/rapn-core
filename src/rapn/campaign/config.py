from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

_COMMON_MC_KEYS = (
    "runs",
    "steps",
    "max_time",
    "seed",
    "workers",
    "sampling",
    "success",
    "failure",
    "report_places",
    "report",
    "record_trace",
    "save_final_marking",
    "benchmark_mode",
    "step_profile",
)


def _load_yaml_mapping(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Campaign YAML must contain a mapping at top level: {path}")
    return data


def _parameter_list(parameters: Any) -> list[dict[str, Any]]:
    if parameters is None:
        return []
    if isinstance(parameters, list):
        return [dict(item) for item in parameters]
    if isinstance(parameters, dict):
        result: list[dict[str, Any]] = []
        for name, spec in parameters.items():
            if isinstance(spec, dict):
                item = dict(spec)
                item.setdefault("name", name)
            else:
                item = {"name": name, "values": spec}
            result.append(item)
        return result
    raise ValueError("Campaign 'parameters' must be a list or mapping.")


def _merge_parameters(common: Any, scenario: Any) -> list[dict[str, Any]]:
    """Merge parameter definitions by name, with scenario definitions winning."""
    merged: dict[str, dict[str, Any]] = {}
    order: list[str] = []

    for item in _parameter_list(common) + _parameter_list(scenario):
        if "name" not in item:
            raise ValueError(f"Campaign parameter is missing 'name': {item}")
        name = str(item["name"])
        if name not in merged:
            order.append(name)
        merged[name] = item

    return [merged[name] for name in order]


def load_campaign_config(path: str | Path) -> dict[str, Any]:
    """Load and normalize a campaign definition.

    Model and output paths are resolved relative to the campaign YAML file.
    """
    campaign_path = Path(path).resolve()
    data = _load_yaml_mapping(campaign_path)

    if not data.get("name"):
        raise ValueError("Campaign config requires a non-empty 'name'.")

    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ValueError("Campaign config requires a non-empty 'scenarios' list.")

    normalized = dict(data)
    normalized["_campaign_path"] = campaign_path
    normalized["_campaign_dir"] = campaign_path.parent

    base_output = str(data.get("output_dir", "results/{campaign_name}"))
    base_output = base_output.format(
        campaign_name=data["name"], experiment_name=data["name"], scenario_name=""
    )
    base_output_path = Path(base_output)
    if not base_output_path.is_absolute():
        base_output_path = (campaign_path.parent / base_output_path).resolve()
    normalized["output_dir"] = base_output_path

    normalized_scenarios: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for raw in scenarios:
        if not isinstance(raw, dict):
            raise ValueError("Each campaign scenario must be a mapping.")
        scenario = dict(raw)
        name = str(scenario.get("name", "")).strip()
        if not name:
            raise ValueError("Each campaign scenario requires a non-empty 'name'.")
        if name in seen_names:
            raise ValueError(f"Duplicate campaign scenario name: {name}")
        seen_names.add(name)

        model = scenario.get("model")
        if not model:
            raise ValueError(f"Campaign scenario '{name}' requires 'model'.")
        model_path = Path(str(model))
        if not model_path.is_absolute():
            model_path = (campaign_path.parent / model_path).resolve()
        scenario["model"] = model_path
        normalized_scenarios.append(scenario)

    normalized["scenarios"] = normalized_scenarios
    return normalized


def build_scenario_mc_config(
    campaign: dict[str, Any],
    scenario: dict[str, Any],
) -> dict[str, Any]:
    """Expand one campaign scenario into a normal RAPN Monte Carlo config."""
    config: dict[str, Any] = {"model": scenario["model"]}

    for key in _COMMON_MC_KEYS:
        if key in scenario:
            config[key] = scenario[key]
        elif key in campaign:
            config[key] = campaign[key]

    config["parameters"] = _merge_parameters(
        campaign.get("parameters"),
        scenario.get("parameters"),
    )

    output_template = scenario.get("output_dir")
    if output_template is None:
        output_dir = Path(campaign["output_dir"]) / str(scenario["name"])
    else:
        rendered = str(output_template).format(
            campaign_name=campaign["name"],
            experiment_name=campaign["name"],
            scenario_name=scenario["name"],
        )
        output_dir = Path(rendered)
        if not output_dir.is_absolute():
            output_dir = (Path(campaign["_campaign_dir"]) / output_dir).resolve()

    config["output_dir"] = output_dir
    return config
