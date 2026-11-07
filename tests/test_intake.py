"""Intake & dependency-down box: alive packages rejected (T-01), unknown
packages pause the pipeline instead of improvising (fail-case catalog)."""

from __future__ import annotations

from seance.models import Ecosystem
from tests.conftest import make_workflow


def test_alive_package_is_rejected_at_intake(sandbox, runs_root):
    result = make_workflow("fastify", Ecosystem.NPM, sandbox, runs_root).run()
    assert result.status == "rejected"
    assert result.survivor is None
    assert result.scorecards == {}


def test_unknown_package_pauses_as_unavailable(sandbox, runs_root):
    # FixtureProvider has no fixture → ProviderError → the dependency-down box:
    # retry-worthy pause, ships nothing, no fabrication.
    result = make_workflow("definitely-not-vendored", Ecosystem.PYPI, sandbox, runs_root).run()
    assert result.status == "unavailable"
    assert result.pr_path is None
