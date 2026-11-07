"""candidate/a · separator-rewrite — the 'cosmetic' change that isn't."""

from __future__ import annotations

from pathlib import Path


def apply(tree: Path) -> None:
    src = tree / "mathbox_cli.py"
    text = src.read_text()
    old = 'return f"{expr} = {mathbox.evaluate(expr)!r}"'
    new = 'return f"{expr} => {mathbox.evaluate(expr)!r}"'
    assert old in text
    src.write_text(text.replace(old, new))
