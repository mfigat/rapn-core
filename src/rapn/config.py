from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def _load_yaml_mapping(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Config YAML must contain a mapping at top level: {path}")
    return data


def _flatten_run_config(data: dict[str, Any]) -> dict[str, Any]:
    """Return a flat run configuration dictionary.

    The loader accepts both a flat format:

        model: net.yaml
        steps: 100

    and a slightly grouped format:

        model: net.yaml
        simulation:
          steps: 100
        output:
          trace_mode: latest
        html:
          mode: embed
          live: 20
    """
    result: dict[str, Any] = {}

    for key, value in data.items():
        if key not in {"simulation", "output", "trace", "html", "analysis"}:
            result[key] = value

    simulation = data.get("simulation", {}) or {}
    output = data.get("output", {}) or {}
    trace = data.get("trace", {}) or {}
    html = data.get("html", {}) or {}
    analysis = data.get("analysis", {}) or {}

    if not isinstance(simulation, dict):
        raise ValueError("Config field 'simulation' must be a mapping.")
    if not isinstance(output, dict):
        raise ValueError("Config field 'output' must be a mapping.")
    if not isinstance(trace, dict):
        raise ValueError("Config field 'trace' must be a mapping.")
    if not isinstance(html, dict):
        raise ValueError("Config field 'html' must be a mapping.")
    if not isinstance(analysis, dict):
        raise ValueError("Config field 'analysis' must be a mapping.")

    result.update(simulation)
    result.update(output)
    result.update(trace)
    result.update(analysis)

    if "mode" in html and "html_mode" not in result:
        result["html_mode"] = html["mode"]
    if "auto_open" in html and "html_auto_open" not in result:
        result["html_auto_open"] = html["auto_open"]
    if "live" in html and "html_live" not in result:
        result["html_live"] = html["live"]
    if "live_interval" in html and "html_live" not in result:
        result["html_live"] = html["live_interval"]

    return result


def load_run_config(config_path: str | Path) -> dict[str, Any]:
    """Load a RAPN run configuration file.

    Paths to the model/network are resolved relative to the config file.
    """
    path = Path(config_path).resolve()
    data = _flatten_run_config(_load_yaml_mapping(path))

    model_value = data.get("model")

    if model_value is not None:
        model_path = Path(str(model_value))

        if not model_path.is_absolute():
            model_path = (path.parent / model_path).resolve()
        data["model"] = str(model_path)

    return data
