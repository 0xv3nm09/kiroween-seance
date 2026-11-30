"""candidate/b · upper-shape — cosmetic change, unjudgeable corpse."""

from __future__ import annotations

from pathlib import Path

OLD = '    ns = time.time_ns()\n    return fmt.format(ns=ns, secs=ns // 1_000_000_000)\n'
NEW = '    ns = time.time_ns()\n    return fmt.format(ns=ns, secs=ns // 1_000_000_000).upper()\n'


def apply(tree: Path) -> None:
    src = tree / "chronos.py"
    text = src.read_text()
    assert OLD in text, "expected the corpse's stamp() not found"
    src.write_text(text.replace(OLD, NEW))
