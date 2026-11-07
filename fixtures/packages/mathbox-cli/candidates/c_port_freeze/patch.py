"""candidate/c · port-freeze — port onto the proven revival, freeze everything."""

from __future__ import annotations

from pathlib import Path

PYPROJECT = """[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "mathbox-cli"
version = "0.2.1"
description = "Pretty-printer for mathbox expressions."
requires-python = ">=3.9"
license = {text = "MIT"}
dependencies = ["mathbox"]
"""


def apply(tree: Path) -> None:
    # the port is metadata-only: the code already speaks the frozen mathbox API.
    # Behaviour (including the inherited intended fixes from the child revival)
    # is the graph workflow's business, not this patch's.
    (tree / "pyproject.toml").write_text(PYPROJECT)
