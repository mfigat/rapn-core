import pytest

from rapn.core.actions import eval_expr
from rapn.core.guards import GuardError, compile_guard, eval_guard


@pytest.mark.parametrize(
    "expression",
    ["x > 0", "x + y >= 4", "max(x, y) == y", "False and missing > 0", "x > 0 and y < 5"],
)
@pytest.mark.parametrize("marking", [{"x": 1, "y": 3}, {"x": 0, "y": 8, "unrelated": 42}, {"x": 1}])
def test_referenced_namespace_preserves_full_namespace_validation(expression, marking):
    try:
        expected = bool(eval_expr(compile_guard(expression, tuple(sorted(marking))), marking))
    except Exception:
        with pytest.raises(GuardError):
            eval_guard(expression, marking)
    else:
        assert eval_guard(expression, marking) == expected


def test_guard_cache_handles_namespace_changes():
    assert eval_guard("x > 0", {"x": 1})
    with pytest.raises(GuardError):
        eval_guard("x > 0", {"y": 1})
    assert not eval_guard("x > 0", {"x": -1, "extra": 1})
