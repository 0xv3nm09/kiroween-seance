"""T-01/T-02 — intake signals: deadness, refusal reasons, blast-radius ranking."""

from __future__ import annotations

import pytest

from seance.models import Ecosystem, PackageRef
from seance.signals import ProviderError
from seance.signals.fixtures import FixtureProvider


@pytest.fixture
def provider() -> FixtureProvider:
    return FixtureProvider()


def test_docopt_is_dead_with_correct_signals(provider):
    s = provider.lookup(PackageRef("docopt", Ecosystem.PYPI))
    assert s.alive is False
    assert s.months_dead >= 100
    assert s.deprecation_notice
    assert s.deadness_reason() is None


def test_alive_package_is_refused_with_reason(provider):  # T-01
    s = provider.lookup(PackageRef("fastify", Ecosystem.NPM))
    assert s.alive is True
    reason = s.deadness_reason()
    assert reason and "alive" in reason


def test_blast_radius_formula(provider):  # T-02
    s = provider.lookup(PackageRef("request", Ecosystem.NPM))
    assert s.blast_radius == s.dependents * s.open_cves * s.months_dead


def test_mal_fixture_carries_advisory(provider):
    s = provider.lookup(PackageRef("evil-leftpad", Ecosystem.NPM))
    assert s.mal_advisories == ["MAL-2026-0001"]


def test_unknown_package_raises_provider_error(provider):
    with pytest.raises(ProviderError):
        provider.lookup(PackageRef("totally-unknown-pkg", Ecosystem.PYPI))


def test_ecosystem_mismatch_raises(provider):
    with pytest.raises(ProviderError):
        provider.lookup(PackageRef("docopt", Ecosystem.NPM))


def test_catalog_ranked_by_blast_radius(provider):
    rows = provider.catalog()
    radii = [r["blast_radius"] for r in rows]
    assert radii == sorted(radii, reverse=True)
    top = rows[0]
    assert top["name"] == "request" and top["open_cves"] > 0
    by_name = {r["name"]: r for r in rows}
    assert by_name["docopt"]["vendored"] is True
    assert by_name["evil-leftpad"]["mal"] is True
