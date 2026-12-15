from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class SimulationTrace:
    """In-memory execution trace for a RAPN simulation.

    ``step_log_interval`` controls temporal down-sampling of the step log.  The
    transition execution log is event based and is therefore not down-sampled.
    ``record_execution_markings`` controls only the initial/final markings
    attached to transition events; step-log markings are kept independently.
    """

    step_log_interval: int = 1
    record_execution_markings: bool = True

    step_log: list[dict[str, Any]] = field(default_factory=list)
    transition_execution_log: list[dict[str, Any]] = field(default_factory=list)
    blocked_transitions_log: list[dict[str, Any]] = field(default_factory=list)
    failed_transitions_log: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.step_log_interval < 1:
            raise ValueError("step_log_interval must be >= 1")

    def should_log_step(self, step_index: int) -> bool:
        return step_index % self.step_log_interval == 0

    def print_trace_stats(self, prefix: str = "") -> None:
        print(
            f"{prefix}"
            f"step_log={len(self.step_log)}, "
            f"transition_execution_log={len(self.transition_execution_log)}, "
            f"blocked_transitions_log={len(self.blocked_transitions_log)}, "
            f"failed_transitions_log={len(self.failed_transitions_log)}"
        )

    def get_recent_blocked(self, n: int = 3) -> list[dict[str, Any]]:
        return self.blocked_transitions_log[-n:]

    def get_recent_steps(self, n: int = 3) -> list[dict[str, Any]]:
        return self.step_log[-n:]

    def get_recent_executions(self, n: int = 3) -> list[dict[str, Any]]:
        return self.transition_execution_log[-n:]

    def get_recent_failed(self, n: int = 3) -> list[dict[str, Any]]:
        return self.failed_transitions_log[-n:]

    def trim_step_log(self, max_entries: int) -> None:
        """Keep only the newest ``max_entries`` step-log entries."""
        if max_entries < 1:
            raise ValueError("max_entries must be >= 1")
        if len(self.step_log) > max_entries:
            del self.step_log[:-max_entries]

    def trim_execution_log(self, max_entries: int) -> None:
        """Bound execution-log history without dropping active transitions.

        Entries whose ``end_time`` is ``None`` are still running and must be
        retained so that a later completion event can update the original
        record.  The limit therefore applies to completed/meta history, while
        all running entries are always preserved.
        """
        if max_entries < 1:
            raise ValueError("max_entries must be >= 1")

        running = [
            entry for entry in self.transition_execution_log if entry.get("end_time") is None
        ]
        finished = [
            entry for entry in self.transition_execution_log if entry.get("end_time") is not None
        ]

        keep_finished = max(0, max_entries - len(running))
        if keep_finished:
            finished = finished[-keep_finished:]
        else:
            finished = []

        self.transition_execution_log[:] = finished + running

    def log_transition_started(
        self,
        *,
        transition_id: int,
        name: str,
        start_time: float,
        duration: float,
        marking: dict[str, Any],
        details: dict[str, Any] | None = None,
    ) -> None:
        entry = {
            "id": transition_id,
            "name": name,
            "event_type": "transition",
            "action_name": None,
            "start_time": start_time,
            "end_time": None,
            "duration": duration,
            "status": "running",
            "reason": None,
            "initial_marking": dict(marking) if self.record_execution_markings else None,
            "final_marking": None,
        }
        if details:
            entry.update(details)
        self.transition_execution_log.append(entry)

    def log_transition_finished(
        self,
        *,
        transition_id: int,
        end_time: float,
        status: str,
        marking: dict[str, Any],
        reason: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        for entry in reversed(self.transition_execution_log):
            if entry.get("id") == transition_id and entry.get("end_time") is None:
                entry["end_time"] = end_time
                entry["status"] = status
                entry["reason"] = reason
                entry["final_marking"] = dict(marking) if self.record_execution_markings else None
                if details:
                    entry.update(details)
                return

        # Defensive fallback. Under normal operation, a matching start event
        # should exist. Keeping a fallback makes traces robust to external log
        # trimming or custom simulator integrations.
        fallback = {
            "id": transition_id,
            "name": "UNKNOWN",
            "event_type": "transition",
            "action_name": None,
            "start_time": None,
            "end_time": end_time,
            "duration": None,
            "status": status,
            "reason": reason,
            "initial_marking": None,
            "final_marking": dict(marking) if self.record_execution_markings else None,
        }
        if details:
            fallback.update(details)
        self.transition_execution_log.append(fallback)

    def log_blocked_transition(
        self,
        *,
        time: float,
        transition: str,
        reason: str,
        marking: dict[str, Any],
        details: dict[str, Any] | None = None,
    ) -> None:
        entry = {
            "time": time,
            "transition": transition,
            "reason": reason,
            "marking": dict(marking),
        }
        if details:
            entry.update(details)
        self.blocked_transitions_log.append(entry)

    def log_transition_failed(
        self,
        *,
        time: float,
        transition: str,
        reason: str,
        marking: dict[str, Any],
        details: dict[str, Any] | None = None,
    ) -> None:
        entry = {
            "time": time,
            "transition": transition,
            "reason": reason,
            "marking": dict(marking),
        }
        if details:
            entry.update(details)
        self.failed_transitions_log.append(entry)

    def log_step(
        self,
        *,
        step_index: int,
        time: float,
        marking: dict[str, Any],
        enabled_transitions: list[str],
        active_transitions: list[str],
        fired_transition_ids: list[int],
        fired_transition_names: list[str],
        active_transition_times: dict[str, list[float]],
        force: bool = False,
    ) -> None:
        if not force and not self.should_log_step(step_index):
            return

        self.step_log.append(
            {
                "step": step_index,
                "time": time,
                "marking": dict(marking),
                "enabled_transitions": list(enabled_transitions),
                "active_transitions": list(active_transitions),
                "active_transition_times": {
                    name: list(values) for name, values in active_transition_times.items()
                },
                "fired_transition_ids": list(fired_transition_ids),
                "fired_transitions": list(fired_transition_names),
            }
        )

    def log_simulation_terminated(
        self,
        *,
        time: float,
        reason: str,
        marking: dict[str, Any],
    ) -> None:
        self.transition_execution_log.append(
            {
                "id": None,
                "name": "Simulation Termination",
                "event_type": "meta",
                "action_name": None,
                "start_time": time,
                "end_time": time,
                "duration": 0.0,
                "status": "terminated",
                "reason": reason,
                "initial_marking": (dict(marking) if self.record_execution_markings else None),
                "final_marking": dict(marking) if self.record_execution_markings else None,
            }
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_log": self.step_log,
            "transition_execution_log": self.transition_execution_log,
            "blocked_transitions_log": self.blocked_transitions_log,
            "failed_transitions_log": self.failed_transitions_log,
        }

    def save_to_json(self, filepath: str | Path) -> None:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as handle:
            json.dump(self.to_dict(), handle, indent=2, ensure_ascii=False)

    def save_step_log_csv(self, filepath: str | Path) -> None:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "step",
                    "time",
                    "marking",
                    "enabled_transitions",
                    "active_transitions",
                    "active_transition_times",
                    "fired_transition_ids",
                    "fired_transitions",
                ],
            )
            writer.writeheader()

            for entry in self.step_log:
                writer.writerow(
                    {
                        "step": entry["step"],
                        "time": entry["time"],
                        "marking": str(entry["marking"]),
                        "enabled_transitions": ", ".join(entry["enabled_transitions"]),
                        "active_transitions": ", ".join(entry["active_transitions"]),
                        "active_transition_times": str(entry["active_transition_times"]),
                        "fired_transition_ids": ", ".join(
                            str(value) for value in entry["fired_transition_ids"]
                        ),
                        "fired_transitions": ", ".join(entry["fired_transitions"]),
                    }
                )

    def save_transition_execution_log_csv(self, filepath: str | Path) -> None:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "id",
                    "name",
                    "event_type",
                    "action_name",
                    "start_time",
                    "end_time",
                    "duration",
                    "status",
                    "reason",
                    "initial_marking",
                    "final_marking",
                ],
            )
            writer.writeheader()

            for entry in self.transition_execution_log:
                writer.writerow(
                    {
                        "id": entry.get("id"),
                        "name": entry.get("name"),
                        "event_type": entry.get("event_type"),
                        "action_name": entry.get("action_name"),
                        "start_time": entry.get("start_time"),
                        "end_time": entry.get("end_time"),
                        "duration": entry.get("duration"),
                        "status": entry.get("status"),
                        "reason": entry.get("reason"),
                        "initial_marking": str(entry.get("initial_marking")),
                        "final_marking": str(entry.get("final_marking")),
                    }
                )

    def save_blocked_transitions_log_csv(self, filepath: str | Path) -> None:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["time", "transition", "reason", "marking"],
            )
            writer.writeheader()

            for entry in self.blocked_transitions_log:
                writer.writerow(
                    {
                        "time": entry.get("time"),
                        "transition": entry.get("transition"),
                        "reason": entry.get("reason"),
                        "marking": str(entry.get("marking")),
                    }
                )

    def save_failed_transitions_log_csv(self, filepath: str | Path) -> None:
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "time",
                    "transition",
                    "reason",
                    "marking",
                    "random_value",
                    "fire_probability",
                    "input_arcs",
                    "failure_output_arcs",
                ],
            )
            writer.writeheader()

            for entry in self.failed_transitions_log:
                writer.writerow(
                    {
                        "time": entry.get("time"),
                        "transition": entry.get("transition"),
                        "reason": entry.get("reason"),
                        "marking": str(entry.get("marking")),
                        "random_value": entry.get("random_value"),
                        "fire_probability": entry.get("fire_probability"),
                        "input_arcs": str(entry.get("input_arcs")),
                        "failure_output_arcs": str(entry.get("failure_output_arcs")),
                    }
                )

    def save_all(self, output_dir: str | Path, *, save_json: bool = False) -> None:
        """Save trace artifacts.

        CSV files are the default interchange format used by RAPN analysis
        utilities.  The combined JSON representation is opt-in because it
        duplicates the same trace information and can be large for long runs.
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        if save_json:
            self.save_to_json(output_path / "trace.json")
        self.save_step_log_csv(output_path / "step_log.csv")
        self.save_transition_execution_log_csv(output_path / "transition_execution_log.csv")
        self.save_blocked_transitions_log_csv(output_path / "blocked_transitions_log.csv")
        self.save_failed_transitions_log_csv(output_path / "failed_transitions_log.csv")
