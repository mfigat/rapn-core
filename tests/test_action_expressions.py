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


def test_compiled_expression_reuses_code_without_reusing_state_values():
    from rapn.core.actions import compile_expr, eval_expr

    expression = "x + 1"
    code = compile_expr(expression, {"x"})
    assert eval_expr(code, {"x": 2}) == 3
    assert eval_expr(compile_expr(expression, {"x"}), {"x": 7}) == 8


def test_compilation_cache_preserves_variable_validation():
    from rapn.core.actions import compile_expr

    names = {"x"}
    compile_expr("x + 1", names)
    names.clear()
    with pytest.raises(ValueError, match="Unknown variable"):
        compile_expr("x + 1", names)
