from __future__ import annotations

from typing import Any


def should_save_trace(config: dict[str, Any], status: str) -> bool:
    policy = config.get("logging", {})
    save_on = policy.get("save_trace_on", [])
    return status in save_on
