"""candidate/c · modernize+freeze-api — the revival that must survive."""

from __future__ import annotations

from pathlib import Path

PYPROJECT = """[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "docopt"
version = "0.6.2"
description = "Command-line argument parser from a docstring."
requires-python = ">=3.9"
license = {text = "MIT"}
"""


def apply(tree: Path) -> None:
    src = tree / "docopt.py"
    text = src.read_text()

    # the four invalid escape sequences (SyntaxWarnings on modern CPython):
    # freeze behaviour by making them raw strings — identical regex semantics.
    fixes = [
        ("name = re.findall('(<\\S*?>)', source)[0]",
         "name = re.findall(r'(<\\S*?>)', source)[0]"),
        ("value = re.findall('\\[default: (.*)\\]', source, flags=re.I)",
         "value = re.findall(r'\\[default: (.*)\\]', source, flags=re.I)"),
        ("matched = re.findall('\\[default: (.*)\\]', description, flags=re.I)",
         "matched = re.findall(r'\\[default: (.*)\\]', description, flags=re.I)"),
        ("split = re.split('\\n *(<\\S+?>|-\\S+?)', doc)[1:]",
         "split = re.split(r'\\n *(<\\S+?>|-\\S+?)', doc)[1:]"),
    ]
    for old, new in fixes:
        assert old in text, f"expected line not found: {old!r}"
        text = text.replace(old, new)
    src.write_text(text)

    (tree / "pyproject.toml").write_text(PYPROJECT)
