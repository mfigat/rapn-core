"""Configuration error handling at the action-expression boundary."""

import pytest

from rapn.core.actions import compile_expr, eval_expr


@pytest.mark.parametrize(
    "expression", ["unknown + 1", "x.real", "x[0]", "sqrt(x, bad=1)", "[x]", "lambda: x"]
)
def test_invalid_action_expressions_are_rejected(expression):
    with pytest.raises(ValueError):
        compile_expr(expression, {"x"})


def test_malformed_action_expression_has_syntax_error():
    with pytest.raises(SyntaxError):
        compile_expr("x +", {"x"})


def test_valid_expression_and_runtime_domain_error():
    code = compile_expr("sqrt(x) + dt", {"x", "dt"})
    assert eval_expr(code, {"x": 9, "dt": 0.1}) == pytest.approx(3.1)
    with pytest.raises(ValueError, match="math domain"):
        eval_expr(code, {"x": -1, "dt": 0.1})
