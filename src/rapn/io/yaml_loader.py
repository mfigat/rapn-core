from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from ..core.actions import compile_expr, eval_expr
from ..engine import RAPNSimulator
from ..model import Transition


def _load_yaml_file(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"YAML file must contain a mapping at top level: {path}")
    return data


def _merge_marking(base: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for place, value in incoming.items():
        if place in result:
            result[place] += value
        else:
            result[place] = value
    return result


def _merge_resource_places(base: list[str], incoming: list[str]) -> list[str]:
    result = list(base)
    for item in incoming:
        if item not in result:
            result.append(item)
    return result


def _collect_model_data(path: Path, visited: set[Path]) -> dict[str, Any]:
    path = path.resolve()

    if path in visited:
        raise ValueError(f"Cyclic include detected for file: {path}")
    visited.add(path)

    data = _load_yaml_file(path)

    merged: dict[str, Any] = {
        "marking": {},
        "transitions": [],
        "resource_places": [],
    }

    includes = data.get("includes", [])
    if not isinstance(includes, list):
        raise ValueError(f"'includes' must be a list in file: {path}")

    for include_str in includes:
        include_path = (path.parent / include_str).resolve()
        included = _collect_model_data(include_path, visited)

        merged["marking"] = _merge_marking(merged["marking"], included.get("marking", {}))
        merged["transitions"].extend(included.get("transitions", []))
        merged["resource_places"] = _merge_resource_places(
            merged["resource_places"], included.get("resource_places", [])
        )

    # local file values
    merged["marking"] = _merge_marking(merged["marking"], data.get("marking", {}))
    merged["transitions"].extend(data.get("transitions", []))
    merged["resource_places"] = _merge_resource_places(
        merged["resource_places"], data.get("resource_places", [])
    )

    # global config: local file overrides included files
    for key in [
        "delta_t",
        "selection_policy",
        "rng_seed",
        "allow_multiple_instances_of_same_transition",
        "live_chart_places",
        "metadata",
    ]:
        if key in data:
            merged[key] = data[key]

    merged["raw"] = data
    visited.remove(path)
    return merged


def _resolve_probability(
    value: Any, marking: dict[str, Any], field_name: str, transition_name: str
) -> float:
    if value is None:
        return 1.0

    if isinstance(value, (int, float)):
        resolved = float(value)

    elif isinstance(value, str):
        if value in marking:
            resolved = float(marking[value])
        else:
            try:
                resolved = float(value)
            except ValueError as exc:
                raise ValueError(
                    f"Invalid {field_name} for transition '{transition_name}': "
                    f"'{value}' is not a number and not a marking key."
                ) from exc
    else:
        raise TypeError(
            f"Invalid {field_name} type for transition '{transition_name}': {type(value).__name__}"
        )

    if not 0.0 <= resolved <= 1.0:
        raise ValueError(
            f"Invalid {field_name} for transition '{transition_name}': {resolved}. "
            "Expected value in [0, 1]."
        )

    return resolved


def _resolve_number(
    value: Any, marking: dict[str, Any], field_name: str, transition_name: str
) -> float:
    if isinstance(value, (int, float)):
        return float(value)

    if isinstance(value, str):
        if value in marking:
            return float(marking[value])
        try:
            return float(value)
        except ValueError as exc:
            raise ValueError(
                f"Invalid {field_name} for transition '{transition_name}': "
                f"'{value}' is not a number and not a marking key."
            ) from exc

    raise TypeError(
        f"Invalid {field_name} type for transition '{transition_name}': {type(value).__name__}"
    )


def _resolve_resource_rates(
    value: dict[str, Any],
    marking: dict[str, Any],
    transition_name: str,
) -> dict[str, float]:
    resource_rates = {}
    # value is expected to be a dict of resource_name -> rate_expression (number or marking key)
    for resource_name, rate_expression in value.items():
        if isinstance(rate_expression, str):
            resolved_rate = float(eval_expr(compile_expr(rate_expression, set(marking)), marking))
        else:
            resolved_rate = _resolve_number(
                rate_expression, marking, f"resource_rates.{resource_name}", transition_name
            )
        resource_rates[resource_name] = resolved_rate
    return resource_rates


# Needed to be able to define a marking value based on another marking, e.g.:
# marking:
#  max_battery: 100
#  battery: max_battery
def _resolve_marking_references(marking: dict[str, Any]) -> dict[str, Any]:
    resolved: dict[str, Any] = {}

    def resolve(key: str, visiting: set[str]) -> Any:
        if key in resolved:
            return resolved[key]
        if key in visiting:
            raise ValueError(f"Cyclic marking reference involving '{key}'")
        value = marking[key]
        if isinstance(value, str) and value in marking:
            value = resolve(value, visiting | {key})
        resolved[key] = value
        return value

    for key in marking:
        resolve(key, set())
    return resolved


def _resolve_resource_limits(
    value: dict[str, Any], marking: dict[str, Any], transition_name: str
) -> dict[str, tuple[float, float]]:
    resolved = {}
    for res, limits in value.items():
        if not isinstance(limits, (list, tuple)) or len(limits) != 2:
            raise ValueError(
                f"Invalid resource_limits.{res} for transition '{transition_name}': "
                "expected [lo, hi]."
            )

        resolved[res] = (
            _resolve_number(limits[0], marking, f"resource_limits.{res}[0]", transition_name),
            _resolve_number(limits[1], marking, f"resource_limits.{res}[1]", transition_name),
        )

    return resolved


def load_rapn_from_yaml(
    yaml_file_path: str | Path,
    marking_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Load a RAPN model and simulation config from YAML.

    Returns resolved marking, Transition objects and simulation configuration.
    Paths are resolved relative to the model for includes. Missing files raise
    OSError; invalid model definitions raise ValueError or loader errors.

    Supported modes:
    1. Single-file model
    2. Top-level model with `includes`, where included YAML files provide
       smaller subnet definitions

    Merge rules:
    - transitions from included files are appended
    - duplicate transition names raise an error
    - markings are summed by place
    - local file config overrides included config
    """
    path = Path(yaml_file_path)
    merged = _collect_model_data(path, visited=set())

    marking = dict(merged.get("marking", {}))
    # Resolve aliases after design parameters are overridden: e.g. initial
    # energy and every team member's capacity must follow the sampled capacity.
    if marking_overrides:
        marking.update(marking_overrides)
    marking = _resolve_marking_references(marking)

    transitions = {}
    for t in merged.get("transitions", []):
        if "name" not in t:
            raise ValueError(f"Transition without name in file: {path}")

        name = t["name"]
        if name in transitions:
            raise ValueError(f"Duplicate transition name detected: {name}")

        fire_probability = _resolve_probability(
            t.get("fire_probability", 1.0),
            marking,
            "fire_probability",
            name,
        )

        if "completion_probability" in t and "completion_failure_probability" in t:
            raise ValueError(
                f"Transition '{name}' specifies both completion_probability and "
                "completion_failure_probability; choose exactly one"
            )

        completion_probability = _resolve_probability(
            t.get("completion_probability", 1.0),
            marking,
            "completion_probability",
            name,
        )
        completion_failure_probability = (
            _resolve_probability(
                t["completion_failure_probability"],
                marking,
                "completion_failure_probability",
                name,
            )
            if "completion_failure_probability" in t
            else None
        )

        transitions[name] = Transition(
            name=name,
            duration=t.get("duration", 1.0),
            sigma=t.get("sigma", 0.0),
            distribution=t.get("distribution", "uniform"),
            input_arcs=t.get("input_arcs", {}),
            output_arcs=t.get("output_arcs", {}),
            fire_failure_output_arcs=t.get("fire_failure_output_arcs", {}),
            completion_failure_output_arcs=t.get("completion_failure_output_arcs", {}),
            inhibitor_arcs=t.get("inhibitor_arcs", {}),
            resource_rates=_resolve_resource_rates(
                t.get("resource_rates", {}),
                marking,
                name,
            ),
            resource_rate_updates=t.get("resource_rate_updates", {}),
            resource_limits=_resolve_resource_limits(
                t.get("resource_limits", {}),
                marking,
                name,
            ),
            rollback_on_inhibition=t.get("rollback_on_inhibition", False),
            guard=t.get("guard"),
            priority=t.get("priority", 1),
            fire_probability=fire_probability,
            completion_probability=completion_probability,
            completion_failure_probability=completion_failure_probability,
            action_updates=t.get("action_updates"),
            action_ctx=t.get("action_ctx", {}),
            allow_multiple_instances=t.get("allow_multiple_instances"),
            completion_mode=t.get("completion_mode", "timed"),
        )

    return {
        "marking": marking,
        "transitions": transitions,
        "resource_places": merged.get("resource_places", []),
        "delta_t": merged.get("delta_t", 1.0),
        "selection_policy": merged.get("selection_policy", "priority"),
        "rng_seed": merged.get("rng_seed"),
        "allow_multiple_instances_of_same_transition": merged.get(
            "allow_multiple_instances_of_same_transition", False
        ),
        "live_chart_places": merged.get("live_chart_places", []),
        "raw": merged.get("raw", {}),
    }


def build_simulator_from_yaml(
    yaml_file_path: str | Path,
    marking_overrides: dict[str, Any] | None = None,
    *,
    rng_seed: int | None = None,
) -> RAPNSimulator:
    """Build a simulator; a supplied seed overrides the model's engine RNG seed.

    This controls transition selection/outcomes. Callers using stochastic action
    expressions or durations must also seed Python's module-level random generator.
    """
    cfg = load_rapn_from_yaml(yaml_file_path, marking_overrides=marking_overrides)
    return RAPNSimulator(
        marking=cfg["marking"],
        transitions=cfg["transitions"],
        delta_t=cfg["delta_t"],
        resource_places=cfg["resource_places"],
        selection_policy=cfg["selection_policy"],
        rng_seed=cfg["rng_seed"] if rng_seed is None else rng_seed,
        allow_multiple_instances_of_same_transition=cfg[
            "allow_multiple_instances_of_same_transition"
        ],
        live_chart_places=cfg["live_chart_places"],
    )
