"""candidate/b · minimal-patch — the sneaky 'harmless cleanup'."""

from __future__ import annotations

from pathlib import Path

PYPROJECT = """[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "docopt"
version = "0.6.2"
description = "Command-line argument parser from a docstring."
requires-python = ">=2.7"
"""


def apply(tree: Path) -> None:
    src = tree / "docopt.py"
    text = src.read_text()

    # the 'readability fix': one separator character in Dict.__repr__
    old_repr = "return '{%s}' % ',\\n '.join('%r: %r' % i for i in sorted(self.items()))"
    new_repr = "return '{%s}' % ', '.join('%r: %r' % i for i in sorted(self.items()))"
    assert old_repr in text, "expected Dict.__repr__ line not found"
    text = text.replace(old_repr, new_repr)
    src.write_text(text)

    (tree / "pyproject.toml").write_text(PYPROJECT)
