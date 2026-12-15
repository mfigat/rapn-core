from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class SceneConfig:
    path: Path
    model: Path
    raw: dict[str, Any]
    window: dict[str, Any] = field(default_factory=dict)
    simulation: dict[str, Any] = field(default_factory=dict)
    panels: dict[str, Any] = field(default_factory=dict)
    chart: dict[str, Any] = field(default_factory=dict)
    timeline: dict[str, Any] = field(default_factory=dict)
    world: dict[str, Any] = field(default_factory=dict)
    objects: list[dict[str, Any]] = field(default_factory=list)
    controls: list[dict[str, Any]] = field(default_factory=list)


def load_scene_config(path: str | Path) -> SceneConfig:
    p = Path(path).resolve()
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    model = Path(data["model"])
    if not model.is_absolute():
        model = (p.parent / model).resolve()
    return SceneConfig(
        path=p,
        model=model,
        raw=data,
        window=data.get("window", {}),
        simulation=data.get("simulation", {}),
        panels=data.get("panels", {}),
        chart=data.get("chart", {}),
        timeline=data.get("timeline", {}),
        world=data.get("world", {}),
        objects=data.get("objects", []),
        controls=data.get("controls", []),
    )
