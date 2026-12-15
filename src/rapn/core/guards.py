# guards.py
"""
Safe evaluation of guard expressions over a Petri net marking.

Guards use the same safe expression evaluator as action_updates.
This keeps guards and actions consistent.
"""

from __future__ import annotations

import ast
from functools import lru_cache
from typing import Any

from .actions import compile_expr, eval_expr


class GuardError(ValueError):
    """Raised when a guard fails validation or evaluation."""


@lru_cache(maxsize=512)
def compile_guard(expr: str, allowed_vars_tuple: tuple[str, ...]):
    """
    Compile and cache a guard expression.

    allowed_vars_tuple is needed because compile_expr validates variable names,
    and tuples are hashable for lru_cache.
    """
    allowed_vars = set(allowed_vars_tuple)

    try:
        return compile_expr(expr, allowed_vars)
    except Exception as e:
        raise GuardError(f"Guard compilation error in '{expr}': {e}") from e


@lru_cache(maxsize=512)
def _referenced_names(expr: str) -> tuple[str, ...]:
    """Only identifiers in the expression affect validation of its namespace."""
    return tuple(
        sorted(
            {
                node.id
                for node in ast.walk(ast.parse(expr, mode="eval"))
                if isinstance(node, ast.Name)
            }
        )
    )


def eval_guard(expr: str | None, marking: dict[str, Any]) -> bool:
    """
    Evaluate a guard expression.

    None means that no guard is defined, so the guard is treated as True.
    """
    if expr is None:
        return True

    try:
        allowed_vars_tuple = tuple(name for name in _referenced_names(expr) if name in marking)
        code = compile_guard(expr, allowed_vars_tuple)
        return bool(eval_expr(code, marking))
    except Exception as e:
        raise GuardError(f"Guard evaluation error in '{expr}': {e}") from e
