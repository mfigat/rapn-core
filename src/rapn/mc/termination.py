from __future__ import annotations

import math
from typing import Any


def _marking(simulator: Any) -> dict[str, Any]:
    marking = getattr(simulator, "marking", {})
    return dict(marking) if isinstance(marking, dict) else marking


def _place_value(marking: dict[str, Any], place: str) -> float:
    try:
        return float(marking.get(place, 0))
    except TypeError:
        return 0.0


def _check_places(
    marking: dict[str, Any],
    places: dict[str, Any],
    initial_marking: dict[str, Any],
) -> bool:
    for place, condition in places.items():
        if isinstance(condition, dict) and (
            not condition or set(condition) - {"gt", "ge", "min", "lt", "le", "max", "eq"}
        ):
            raise ValueError(f"Invalid termination condition for {place!r}: {condition!r}")
    for place, condition in places.items():
        value = _place_value(marking, place)

        if isinstance(condition, dict):
            if "gt" in condition and not (
                value > _resolve_value(condition["gt"], marking, initial_marking)
            ):
                return False

            if "ge" in condition and not (
                value >= _resolve_value(condition["ge"], marking, initial_marking)
            ):
                return False

            if "min" in condition and not (
                value >= _resolve_value(condition["min"], marking, initial_marking)
            ):
                return False

            if "lt" in condition and not (
                value < _resolve_value(condition["lt"], marking, initial_marking)
            ):
                return False

            if "le" in condition and not (
                value <= _resolve_value(condition["le"], marking, initial_marking)
            ):
                return False

            if "max" in condition and not (
                value <= _resolve_value(condition["max"], marking, initial_marking)
            ):
                return False

            if "eq" in condition and not (
                value == _resolve_value(condition["eq"], marking, initial_marking)
            ):
                return False
        else:
            if value < _resolve_value(condition, marking, initial_marking):
                return False

    return True


def _resolve_value(
    value: Any,
    marking: dict[str, Any],
    initial_marking: dict[str, Any],
) -> float:
    if isinstance(value, str):
        if value.startswith("initial."):
            place = value.removeprefix("initial.")
            return _place_value(initial_marking, place)

        if value.startswith("current."):
            place = value.removeprefix("current.")
            return _place_value(marking, place)

    return float(value)


def time_limit_reached(final_time: float, max_time: float | None) -> bool:
    # Repeated 0.1 s additions can finish 100,000 steps just below 10,000 s.
    return max_time is not None and (
        final_time >= max_time or math.isclose(final_time, max_time, rel_tol=0.0, abs_tol=1e-7)
    )


def _reject_resource_error(marking: dict[str, Any]) -> None:
    # Numerical/model-contract errors are not stochastic mission failures.
    # Reject before reporting, even when final markings are not saved.
    if _place_value(marking, "_resource_error") != 0:
        raise ValueError("Resource integration error: Monte Carlo run is invalid")


def should_stop_mc(simulator, max_time, success, failure, initial_marking) -> bool:
    marking = _marking(simulator)
    _reject_resource_error(marking)
    return bool(
        (failure.get("places") and _check_places(marking, failure["places"], initial_marking))
        or (success.get("places") and _check_places(marking, success["places"], initial_marking))
        or _place_value(marking, "Failed") > 0
        or _place_value(marking, "Done") > 0
        or time_limit_reached(getattr(simulator, "time", 0.0), max_time)
    )


def classify_termination(
    simulator: Any,
    steps: int,
    max_time: float | None,
    success: dict[str, Any] | None = None,
    failure: dict[str, Any] | None = None,
    initial_marking: dict[str, Any] | None = None,
) -> tuple[str, str]:

    marking = _marking(simulator)
    _reject_resource_error(marking)
    initial_marking = initial_marking or marking
    executed_steps = getattr(simulator, "step_index", steps)
    final_time = getattr(simulator, "time", 0.0)

    success = success or {}
    failure = failure or {}

    # Failure has higher priority than success if both conditions are satisfied.
    if failure.get("places") and _check_places(marking, failure["places"], initial_marking):
        return "failed", "failure_condition_reached"

    if _place_value(marking, "Failed") > 0:
        return "failed", "failed_reached"

    if success.get("places") and _check_places(marking, success["places"], initial_marking):
        return "completed", "success_condition_reached"

    # Backward-compatible default success.

    if _place_value(marking, "Done") > 0:
        return "completed", "done_reached"

    if time_limit_reached(final_time, max_time):
        return "timeout", "time_limit"

    if executed_steps < steps:
        return "terminated", "normal_termination"

    # Step limit is not success unless explicitly accepted.
    if success.get("accept_step_limit", False):
        return "completed", "step_limit_accepted"

    return "timeout", "step_limit"
