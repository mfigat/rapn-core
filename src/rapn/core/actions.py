import ast
import math
import random
from functools import lru_cache
from typing import Any

# ==========================
# Functions


# Example: Gaussian hill terrain height function
def terrain_height_gaussian(x, y, cx, cy, sx, sy, height):
    """Gaussian hill height at position (x, y)."""
    dx = (x - cx) / sx
    dy = (y - cy) / sy
    return height * math.exp(-(dx * dx + dy * dy))


def terrain_slope_angle_gaussian(x, y, cx, cy, sx, sy, height):
    """Slope angle in radians for a Gaussian hill."""
    eps = 1.0

    h_x_plus = terrain_height_gaussian(x + eps, y, cx, cy, sx, sy, height)
    h_x_minus = terrain_height_gaussian(x - eps, y, cx, cy, sx, sy, height)
    h_y_plus = terrain_height_gaussian(x, y + eps, cx, cy, sx, sy, height)
    h_y_minus = terrain_height_gaussian(x, y - eps, cx, cy, sx, sy, height)

    dhdx = (h_x_plus - h_x_minus) / (2.0 * eps)
    dhdy = (h_y_plus - h_y_minus) / (2.0 * eps)

    gradient_norm = math.sqrt(dhdx * dhdx + dhdy * dhdy)
    return math.atan(gradient_norm)


def terrain_slope_signed_gaussian(x, y, theta, cx, cy, sx, sy, height):
    """Signed terrain slope along the robot heading direction."""
    eps = 1.0

    h0 = terrain_height_gaussian(x, y, cx, cy, sx, sy, height)

    x1 = x + eps * math.cos(theta)
    y1 = y + eps * math.sin(theta)
    h1 = terrain_height_gaussian(x1, y1, cx, cy, sx, sy, height)

    return (h1 - h0) / eps


# ==========================


def lookup(values, index):
    """Read one finite number from immutable model data; reject fractional indices."""
    if not isinstance(values, (list, tuple)) or not math.isfinite(index) or int(index) != index:
        raise ValueError("lookup requires a sequence and an integer index")
    if not 0 <= index < len(values):
        raise ValueError("lookup index outside model data")
    value = float(values[int(index)])
    if not math.isfinite(value):
        raise ValueError("lookup requires finite numeric model data")
    return value


ALLOWED_FUNCS = {
    "lookup": lookup,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "sqrt": math.sqrt,
    "abs": abs,
    "min": min,
    "max": max,
    "fabs": math.fabs,
    "atan2": math.atan2,
    "wrap_pi": lambda a, pi=math.pi: ((a + pi) % (2 * pi)) - pi,
    "clamp": lambda x, lo, hi: min(max(x, lo), hi),
    "pi": math.pi,  # <- enable use of pi constant,
    "random": random.random,
    "randint": random.randint,
    "uniform": random.uniform,
    "mod": lambda x, y: divmod(x, y)[1],
    "fmod": lambda x, y: x - int(x / y) * y,
    "slope_region": (
        lambda x, y, xmin, xmax, ymin, ymax, slope: (
            slope if xmin <= x <= xmax and ymin <= y <= ymax else 0.0
        )
    ),
    "terrain_height_gaussian": terrain_height_gaussian,
    "terrain_slope_angle": terrain_slope_angle_gaussian,
    "terrain_slope_signed": terrain_slope_signed_gaussian,
}

ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Name,
    ast.Load,
    ast.Call,
    ast.IfExp,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Pow,
    ast.Mod,
    ast.FloorDiv,
    ast.UAdd,
    ast.USub,
    ast.Not,  # <- optional 'not'
    ast.Compare,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.BoolOp,
    ast.And,
    ast.Or,  # <- and / or
)


def _check_safe(node: ast.AST, allowed_vars: set):
    if not isinstance(node, ALLOWED_NODES):
        raise ValueError(f"Disallowed syntax: {type(node).__name__}")

    # Direct control of bool-ops (and/or)
    if isinstance(node, ast.BoolOp):
        if not isinstance(node.op, (ast.And, ast.Or)):
            raise ValueError("Only 'and'/'or' are allowed")
        for v in node.values:
            _check_safe(v, allowed_vars)
        return

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in ALLOWED_FUNCS:
            raise ValueError("Only whitelisted functions allowed")
        if node.keywords:
            raise ValueError("No keyword args allowed")

    if isinstance(node, ast.Name):
        if node.id not in allowed_vars and node.id not in ALLOWED_FUNCS:
            raise ValueError(f"Unknown variable: {node.id}")

    # Block potentially dangerous constructs, e.g., attribute access, subscripting, imports, comprehensions, lambdas, etc.
    if isinstance(
        node,
        (
            ast.Attribute,
            ast.Subscript,
            ast.Lambda,
            ast.Import,
            ast.ImportFrom,
            ast.List,
            ast.Tuple,
            ast.Set,
            ast.Dict,
            ast.ListComp,
            ast.SetComp,
            ast.DictComp,
            ast.GeneratorExp,
        ),
    ):
        raise ValueError(f"Forbidden construct: {type(node).__name__}")

    for ch in ast.iter_child_nodes(node):
        _check_safe(ch, allowed_vars)


def compile_expr(expr: str, allowed_vars: set):
    return _compile_expr_cached(expr, frozenset(allowed_vars))


@lru_cache(maxsize=1024)
def _compile_expr_cached(expr: str, allowed_vars: frozenset):
    # Cache code, never values. The variable schema remains part of validation.
    tree = ast.parse(expr, mode="eval")
    _check_safe(tree, allowed_vars)
    return compile(tree, "<expr>", "eval")


def eval_expr(code, env: dict[str, Any]):
    return eval(code, {"__builtins__": {}, **ALLOWED_FUNCS}, env)
