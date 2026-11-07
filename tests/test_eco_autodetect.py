"""Review fix — the demo's cold open must never depend on a flag.

`seance revive evil-leftpad` (no --eco) used to die at intake with a provider
error because the CLI defaulted to pypi. The graveyard catalog knows every
fixture's ecosystem; the CLI and the API both auto-route from it now.
"""

from __future__ import annotations

import pytest

from seance.cli import _resolve_eco
from seance.signals.fixtures import FixtureProvider


@pytest.fixture
def provider() -> FixtureProvider:
    return FixtureProvider()


def test_catalog_knows_every_fixture_ecosystem(provider):
    assert provider.ecosystem_of("evil-leftpad") == "npm"
    assert provider.ecosystem_of("docopt") == "pypi"
    assert provider.ecosystem_of("mathbox-cli") == "pypi"
    assert provider.ecosystem_of("totally-unknown") is None


def test_explicit_eco_always_wins(provider):
    assert _resolve_eco("evil-leftpad", "pypi", provider) == "pypi"


def test_missing_eco_routes_from_the_catalog(provider):
    assert _resolve_eco("evil-leftpad", None, provider) == "npm"
    assert _resolve_eco("fastify", None, provider) == "npm"


def test_unknown_name_falls_back_to_pypi(provider):
    assert _resolve_eco("totally-unknown", None, provider) == "pypi"
