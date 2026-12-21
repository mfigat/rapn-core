from __future__ import annotations

from collections.abc import MutableMapping, MutableSequence
from typing import Any


def _find_named(container: Any, name: str) -> Any:
    """Find a named object in dict/list/object containers."""
    if isinstance(container, MutableMapping):
        if name in container:
            return container[name]
        # Some models keep objects as dicts with a 'name' field.
        for value in container.values():
            if isinstance(value, MutableMapping) and value.get("name") == name:
                return value
        raise KeyError(name)

    if isinstance(container, MutableSequence) or isinstance(container, tuple):
        for value in container:
            if getattr(value, "name", None) == name:
                return value
            if isinstance(value, MutableMapping) and value.get("name") == name:
                return value
        raise KeyError(name)

    if hasattr(container, name):
        return getattr(container, name)

    raise KeyError(name)


def _get_child(obj: Any, token: str) -> Any:
    if isinstance(obj, MutableMapping):
        return obj[token]
    if isinstance(obj, MutableSequence) and token.isdigit():
        return obj[int(token)]
    if hasattr(obj, token):
        return getattr(obj, token)
    return _find_named(obj, token)


def _set_child(obj: Any, token: str, value: Any) -> None:
    if isinstance(obj, MutableMapping):
        obj[token] = value
        return
    if isinstance(obj, MutableSequence) and token.isdigit():
        obj[int(token)] = value
        return
    if hasattr(obj, token):
        setattr(obj, token, value)
        return
    raise KeyError(token)


def set_path(root: Any, path: str, value: Any) -> None:
    """Set a value using a dotted path, e.g. transitions.Detect.duration.

    Works with nested objects, dictionaries, lists, and name-indexed collections.
    The final dictionary key may be new; intermediate keys and object attributes
    must exist. Empty path components raise ValueError; missing targets raise
    KeyError and out-of-range list indices raise IndexError.
    """
    tokens = path.split(".")
    if any(not token.strip() for token in tokens):
        raise ValueError("Injection path must contain nonempty dotted components.")

    obj = root
    for token in tokens[:-1]:
        obj = _get_child(obj, token)
    _set_child(obj, tokens[-1], value)


def inject_parameters(
    simulator: Any,
    parameters: dict[str, Any],
    targets: dict[str, str] | None = None,
) -> None:
    """Inject sampled values into a simulator.

    If a parameter has no target, it is kept only as metadata in the MC result.
    """
    if not targets:
        return

    for name, value in parameters.items():
        if name not in targets:
            continue
        set_path(simulator, targets[name], value)
