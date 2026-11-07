"""candidate/c · ast-exorcist — the CVE exorcism that must survive."""

from __future__ import annotations

from pathlib import Path

NEW_IMPL = '''"""Mathbox — evaluate arithmetic expressions. Revived: strict AST evaluator.

CVE-2026-00042: the 0.x implementation used eval(), which let crafted strings
reach Python introspection (e.g. "().__class__.__name__" -> 'tuple'). The
exorcist replaces eval with an AST walk: identical results and identical error
types on the whole clean surface; the introspection class is rejected outright.
"""

import ast
import operator

_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.FloorDiv: operator.floordiv,
    ast.Pow: operator.pow,
}


class _UnsafeExpression(ValueError):
    """The expression leaves the arithmetic grammar (security boundary)."""


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        raise _UnsafeExpression("constants must be numbers")
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.USub):
            return -_eval_node(node.operand)
        if isinstance(node.op, ast.UAdd):
            return +_eval_node(node.operand)
        raise _UnsafeExpression("operator not allowed")
    if isinstance(node, ast.Name):
        raise NameError(f"name '{node.id}' is not defined")
    raise _UnsafeExpression(f"expression of type {type(node).__name__} is not allowed")


def evaluate(expr):
    """Evaluate an arithmetic expression (public API unchanged).

    >>> evaluate("1 + 2 * 3")
    7
    """
    # filename="<string>" keeps SyntaxError text byte-identical to eval's
    tree = ast.parse(expr, mode="eval", filename="<string>")
    return _eval_node(tree)
'''


def apply(tree: Path) -> None:
    (tree / "mathbox.py").write_text(NEW_IMPL)
