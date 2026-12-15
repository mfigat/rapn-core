from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MonteCarloRunResult:
    run_id: int
    seed: int | None
    status: str
    termination_reason: str
    requested_steps: int
    executed_steps: int
    final_time: float
    wall_time: float
    parameters: dict[str, Any] = field(default_factory=dict)
    reported_values: dict[str, object] = field(default_factory=dict)
    final_marking: dict[str, Any] = field(default_factory=dict)


@dataclass
class MonteCarloExperimentResult:
    runs: list[MonteCarloRunResult]
    metadata: dict[str, Any] = field(default_factory=dict)

    def wall_times(self) -> list[float]:
        return [r.wall_time for r in self.runs]

    def final_times(self) -> list[float]:
        return [r.final_time for r in self.runs]
