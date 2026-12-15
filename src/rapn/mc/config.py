from pathlib import Path
from typing import Any

import yaml


def load_mc_config(config: str | Path | dict[str, Any]) -> dict[str, Any]:
    if isinstance(config, dict):
        data = dict(config)
        config_dir = Path.cwd()  # fallback
    else:
        config_path = Path(config)
        with config_path.open() as f:
            data = yaml.safe_load(f) or {}

        config_dir = config_path.parent

    if "model" not in data:
        raise ValueError("Monte Carlo config requires 'model'.")

    model_path = Path(data["model"])
    if not model_path.is_absolute():
        model_path = (config_dir / model_path).resolve()
    data["model"] = model_path

    output_dir = Path(data.get("output_dir", "mc_results"))
    if not output_dir.is_absolute():
        output_dir = (config_dir / output_dir).resolve()
    data["output_dir"] = output_dir

    # defaults
    data.setdefault("runs", 10)
    data.setdefault("steps", 100)
    data.setdefault("parameters", {})
    data.setdefault("sampling", {"mode": "grid"})
    data.setdefault("success", {"places": {"Done": 1}})
    data.setdefault("failure", {"places": {"Failed": 1}})
    data.setdefault("report", {"html": False})

    return data
