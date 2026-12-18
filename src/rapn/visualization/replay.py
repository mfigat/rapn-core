"""Read an existing full JSON trace; never simulate or evaluate model expressions."""

from __future__ import annotations

import bisect
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from rapn.io.yaml_loader import (
    _collect_model_data,
    _resolve_marking_references,
    _resolve_resource_limits,
)

REGENERATE = "Regenerate with --trace-detail full --step-log-interval 1 --save-trace-json (including step 0)."
ARC_FIELDS = (
    "input_arcs",
    "output_arcs",
    "inhibitor_arcs",
    "fire_failure_output_arcs",
    "completion_failure_output_arcs",
)


def number(value: Any, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label}: expected a finite number. {REGENERATE}")
    return float(value)


@dataclass
class Topology:
    marking: dict
    transitions: dict
    places: list[str]
    resources: list[str]
    limits: dict[str, tuple[float, float]]


def load_topology(path: Path) -> Topology:
    # Reuse the YAML loader's include/merge rules, but not load_rapn_from_yaml:
    # the latter evaluates resource-rate expressions and constructs transitions.
    raw = _collect_model_data(path, set())
    marking = _resolve_marking_references(raw["marking"])
    for key, value in marking.items():
        number(value, f"model marking {key}")
    transitions = {}
    places = set()
    limits = {}
    for t in raw["transitions"]:
        name = t.get("name")
        if not isinstance(name, str) or not name or name in transitions:
            raise ValueError("Missing or duplicate transition name")
        transitions[name] = t
        for field in ARC_FIELDS:
            arcs = t.get(field, {})
            if not isinstance(arcs, dict):
                raise ValueError(f"{name}.{field}: expected a mapping")
            for place, weight in arcs.items():
                number(weight, f"{name}.{field}.{place}")
                if place not in marking:
                    raise ValueError(
                        f"Arc place {place!r} has no initial marking; unsupported by replay MVP"
                    )
                places.add(place)
        for resource, bounds in _resolve_resource_limits(
            t.get("resource_limits", {}), marking, name
        ).items():
            for value in bounds:
                number(value, f"limit {resource}")
            if bounds[0] >= bounds[1] or resource in limits and limits[resource] != bounds:
                raise ValueError(
                    f"Inconsistent resource limits for {resource}; no single display range"
                )
            limits[resource] = bounds
    if not (places | set(raw["resource_places"])) <= marking.keys():
        raise ValueError("Resource places must have initial markings")
    if len(places) + len(transitions) > 24:
        raise ValueError("Replay MVP supports small networks (at most 24 displayed nodes)")
    return Topology(marking, transitions, sorted(places), raw["resource_places"], limits)


@dataclass
class Replay:
    topology: Topology
    steps: list[dict]
    executions: list[dict]
    events: list[dict]
    warnings: list[str]

    @property
    def end_time(self) -> float:
        return self.steps[-1]["time"]

    def state_at(self, time: float) -> dict:
        """Zero-order hold: never interpolate physical values or infer token movement."""
        index = bisect.bisect_right([s["time"] for s in self.steps], time + 1e-9) - 1
        return self.steps[max(index, 0)]

    def active_at(self, time: float) -> list[dict]:
        return [
            e
            for e in self.executions
            if e["start_time"] <= time + 1e-9
            and (e["end_time"] is None or time < e["end_time"] - 1e-9)
        ]


def load_replay(model: Path, trace: Path) -> Replay:
    topology = load_topology(model)
    data = json.loads(trace.read_text(encoding="utf-8"))

    def finite_values(value):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError(f"Non-finite number in trace. {REGENERATE}")
        if isinstance(value, dict):
            for item in value.values():
                finite_values(item)
        elif isinstance(value, list):
            for item in value:
                finite_values(item)

    finite_values(data)
    required = (
        "step_log",
        "transition_execution_log",
        "blocked_transitions_log",
        "failed_transitions_log",
    )
    if not isinstance(data, dict) or any(not isinstance(data.get(k), list) for k in required):
        raise ValueError(f"Expected all four JSON trace logs. {REGENERATE}")
    steps = data["step_log"]
    if not steps:
        raise ValueError(f"Empty step log. {REGENERATE}")
    allowed = set(topology.marking) | {"_resource_error"}
    for t in topology.transitions.values():
        allowed.update((t.get("action_updates") or {}).keys())

    def marking_check(marking):
        if (
            not isinstance(marking, dict)
            or not set(topology.marking) <= marking.keys()
            or not marking.keys() <= allowed
        ):
            raise ValueError(f"Trace marking does not match model fields. {REGENERATE}")
        for key, value in marking.items():
            number(value, f"marking {key}")

    previous = -1.0
    for i, step in enumerate(steps):
        if not isinstance(step, dict) or type(step.get("step")) is not int or step["step"] != i:
            raise ValueError(f"Missing initial step or gaps in step numbering. {REGENERATE}")
        time = number(step.get("time"), "step time")
        if time < 0 or time < previous or i == 0 and abs(time) > 1e-9:
            raise ValueError(f"Invalid or decreasing step time. {REGENERATE}")
        previous = time
        marking_check(step.get("marking"))
        for field in ("enabled_transitions", "active_transitions", "fired_transitions"):
            names = step.get(field)
            if not isinstance(names, list) or any(n not in topology.transitions for n in names):
                raise ValueError(f"Invalid transition identifiers in {field}. {REGENERATE}")
        times = step.get("active_transition_times")
        if not isinstance(times, dict) or set(times) != set(step["active_transitions"]):
            raise ValueError(f"Invalid active transition times. {REGENERATE}")
        for values in times.values():
            if not isinstance(values, list):
                raise ValueError(f"Invalid remaining times. {REGENERATE}")
            for value in values:
                if number(value, "remaining time") < -1e-9:
                    raise ValueError("Negative remaining time")
    for key, value in topology.marking.items():
        if not math.isclose(steps[0]["marking"][key], value, rel_tol=1e-9, abs_tol=1e-9):
            raise ValueError(
                f"Initial marking differs from model at {key}; supply the exact configured YAML"
            )
    executions, events, ids = [], [], {}
    end = steps[-1]["time"]

    def event(time, kind, name, ident=None, reason=None):
        time = number(time, f"{kind} time")
        if time < -1e-9 or time > end + 1e-9:
            raise ValueError(f"Event outside observed timeline. {REGENERATE}")
        events.append(dict(time=time, kind=kind, name=name, id=ident, reason=reason))

    for entry in data["transition_execution_log"]:
        if not isinstance(entry, dict):
            raise ValueError("Invalid execution entry")
        name, ident = entry.get("name"), entry.get("id")
        if (
            entry.get("event_type") == "meta"
            and name == "Simulation Termination"
            and ident is None
            and entry.get("status") == "terminated"
        ):
            event(entry.get("start_time"), "terminated", name, reason=entry.get("reason"))
            continue
        if (
            entry.get("event_type") != "transition"
            or name not in topology.transitions
            or type(ident) is not int
            or ident in ids
        ):
            raise ValueError(f"Unknown/duplicate execution identifier or event type. {REGENERATE}")
        start = number(entry.get("start_time"), "execution start")
        if number(entry.get("duration"), "execution duration") < 0:
            raise ValueError("Negative execution duration")
        finish = entry.get("end_time")
        status = entry.get("status")
        if status not in {"running", "completed", "failed", "inhibited", "interrupted"}:
            raise ValueError(f"Unsupported execution status: {status!r}")
        if (finish is None) != (status == "running"):
            raise ValueError(f"Inconsistent execution end/status. {REGENERATE}")
        event(start, "started", name, ident)
        if finish is not None:
            if number(finish, "execution end") < start:
                raise ValueError("Execution ends before start")
            event(finish, status, name, ident, entry.get("reason"))
        for field in ("initial_marking", "final_marking"):
            if entry.get(field) is not None:
                marking_check(entry[field])
        ids[ident] = entry
        executions.append(entry)
    for step in steps:
        fired = step.get("fired_transition_ids")
        if not isinstance(fired, list) or len(fired) != len(step["fired_transitions"]):
            raise ValueError(f"Invalid fired execution identifiers. {REGENERATE}")
        for ident, name in zip(fired, step["fired_transitions"], strict=True):
            if type(ident) is not int or ident not in ids or ids[ident]["name"] != name:
                raise ValueError(
                    f"Fired execution identifier does not match execution log. {REGENERATE}"
                )
    for log, kind in (("blocked_transitions_log", "blocked"), ("failed_transitions_log", "failed")):
        for entry in data[log]:
            if not isinstance(entry, dict) or entry.get("transition") not in topology.transitions:
                raise ValueError(f"Invalid transition in {log}. {REGENERATE}")
            ident = entry.get("id")
            if ident is not None and (
                type(ident) is not int
                or ident not in ids
                or ids[ident]["name"] != entry["transition"]
            ):
                raise ValueError(f"Unknown diagnostic execution identifier. {REGENERATE}")
            marking_check(entry.get("marking"))
            event(
                entry.get("time"), kind, entry["transition"], entry.get("id"), entry.get("reason")
            )
    # Stable sorting retains distinct concurrent instances, including zero-duration events.
    events.sort(key=lambda e: e["time"])
    warnings = [
        "Matching names and initial marking do not prove model identity; retain YAML, trace and revision together.",
        "Empty diagnostic logs do not prove absence of blocks/failures; logging configuration is not stored in this JSON.",
    ]
    return Replay(topology, steps, executions, events, warnings)
