"""Shared fixtures for the eval harness. Test names mirror the E-01…E-09 scenarios."""

from __future__ import annotations

from pathlib import Path

import pytest

from seance.crew.workflow import ReviveWorkflow
from seance.models import Ecosystem
from seance.sandbox.dummy import DummySandbox

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = REPO_ROOT / "fixtures" / "packages"

N_EXAMPLES = 16  # small but real corpus: keeps the suite fast, still differential


@pytest.fixture
def sandbox() -> DummySandbox:
    return DummySandbox()


@pytest.fixture
def runs_root(tmp_path: Path) -> Path:
    return tmp_path / "runs"


def make_workflow(
    name: str,
    ecosystem: Ecosystem,
    sandbox,
    runs_root: Path,
    consent=None,
    n_examples: int = N_EXAMPLES,
) -> ReviveWorkflow:
    """Headless workflow with a consent callback (never None — FR-10)."""
    if consent is None:
        consent = lambda survivor, card: True  # noqa: E731 — scripted operator
    return ReviveWorkflow(
        name,
        ecosystem,
        sandbox=sandbox,
        consent=consent,
        n_examples=n_examples,
        runs_root=runs_root,
        fixture_root=FIXTURE_ROOT,
    )
