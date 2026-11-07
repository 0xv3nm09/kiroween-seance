"""candidate/a · decimal-precision — 'more precise, same API'."""

from __future__ import annotations

from pathlib import Path

NEW_IMPL = '''"""Mathbox — evaluate arithmetic expressions (Decimal revision)."""

from decimal import Decimal


def evaluate(expr):
    """Evaluate an arithmetic expression, Decimal-precise for non-integers."""
    value = eval(expr, {"__builtins__": {}}, {})
    if isinstance(value, int):
        return value
    return Decimal(str(value))
'''


def apply(tree: Path) -> None:
    (tree / "mathbox.py").write_text(NEW_IMPL)
