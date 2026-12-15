from __future__ import annotations

import itertools
import random
from typing import Any


def _as_parameter_list(parameters: dict[str, Any] | list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalize both old and new parameter configuration formats.

    Supported old format:
        parameters:
          duration_scale:
            values: [0.8, 1.0, 1.2]

    Supported new format:
        parameters:
          - name: duration_scale
            target: transitions.Detect.duration
            values: [0.8, 1.0, 1.2]
    """
    if isinstance(parameters, list):
        return parameters

    result: list[dict[str, Any]] = []
    for name, spec in parameters.items():
        if isinstance(spec, dict):
            item = dict(spec)
            item.setdefault("name", name)
        else:
            item = {"name": name, "values": spec}
        result.append(item)
    return result


def _sample_value(spec: dict[str, Any], rng: random.Random) -> Any:
    if "values" in spec:
        return rng.choice(list(spec["values"]))

    distribution = spec.get("distribution")

    if distribution == "uniform":
        return rng.uniform(float(spec["min"]), float(spec["max"]))

    if distribution == "int_uniform":
        return rng.randint(int(spec["min"]), int(spec["max"]))

    if distribution == "normal":
        value = rng.gauss(float(spec["mean"]), float(spec["sigma"]))
        if "min" in spec:
            value = max(float(spec["min"]), value)
        if "max" in spec:
            value = min(float(spec["max"]), value)
        return value

    if distribution == "choice":
        return rng.choice(list(spec["choices"]))

    if "value" in spec:
        return spec["value"]

    raise ValueError(
        f"Unsupported parameter specification for {spec.get('name', '<unnamed>')}: {spec}"
    )


def generate_parameter_sets(
    parameters: dict[str, Any] | list[dict[str, Any]],
    *,
    mode: str = "grid",
    samples: int | None = None,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Generate parameter sets.

    mode='grid' creates all combinations for parameters with `values`.
    mode='random' creates `samples` independent samples from distributions/choices.
    """
    if not parameters:
        return [{}]

    param_list = _as_parameter_list(parameters)
    rng = random.Random(seed)

    if mode == "grid":
        keys = [p["name"] for p in param_list]
        value_lists = []
        for p in param_list:
            if "values" not in p:
                raise ValueError(
                    f"Grid sampling requires 'values' for parameter {p.get('name', '<unnamed>')}"
                )
            value_lists.append(list(p["values"]))

        return [dict(zip(keys, combo, strict=False)) for combo in itertools.product(*value_lists)]

    if mode == "random":
        if samples is None:
            raise ValueError("Random sampling requires 'samples'.")
        result: list[dict[str, Any]] = []
        for _ in range(samples):
            result.append({p["name"]: _sample_value(p, rng) for p in param_list})
        return result

    raise ValueError(f"Unsupported sampling mode: {mode}")


def parameter_targets(parameters: dict[str, Any] | list[dict[str, Any]]) -> dict[str, str]:
    """Return mapping from parameter name to injection target path."""
    result: dict[str, str] = {}
    for p in _as_parameter_list(parameters):
        if "target" in p:
            result[p["name"]] = p["target"]
    return result
