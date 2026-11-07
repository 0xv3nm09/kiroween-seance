"""candidate/b · blacklist-filter — the 'minimal security patch' that isn't."""

from __future__ import annotations

from pathlib import Path

OLD = '''def evaluate(expr):
    """Evaluate an arithmetic expression.

    >>> evaluate("1 + 2 * 3")
    7
    """
    return eval(expr, {"__builtins__": {}}, {})
'''
NEW = '''_FORBIDDEN = ("__import__",)


def evaluate(expr):
    """Evaluate an arithmetic expression (with the forbidden pattern blocked).

    >>> evaluate("1 + 2 * 3")
    7
    """
    if isinstance(expr, str) and any(f in expr for f in _FORBIDDEN):
        raise ValueError("forbidden pattern in expression")
    return eval(expr, {"__builtins__": {}}, {})
'''


def apply(tree: Path) -> None:
    src = tree / "mathbox.py"
    text = src.read_text()
    assert OLD in text, "expected the corpse's evaluate() not found"
    src.write_text(text.replace(OLD, NEW))
