"""OSV malicious-code detection (pure logic, no network) + the exhume
metadata exemption + the E-06 provider retry budget — the named gaps from the
end-to-end audit.
"""

from __future__ import annotations

import json

from seance.exhume import exhume
from seance.models import Ecosystem, PackageRef, Signals
from seance.signals import ProviderError
from seance.signals.fixtures import FixtureProvider
from seance.signals.osv import _malicious_ids
from tests.conftest import make_workflow

# ----------------------------------------------------------------- OSV MAL ids


def test_mal_by_type_list():
    vulns = [{"id": "GHSA-xxxx", "database_specific": {"type": ["MALICIOUS_CODE"]}}]
    assert _malicious_ids(vulns) == ["GHSA-xxxx"]


def test_mal_by_type_string_case_insensitive():
    vulns = [{"id": "GHSA-yyyy", "database_specific": {"type": "malicious_code"}}]
    assert _malicious_ids(vulns) == ["GHSA-yyyy"]


def test_mal_by_id_prefix_fallback():
    vulns = [{"id": "MAL-2026-0001"}]
    assert _malicious_ids(vulns) == ["MAL-2026-0001"]


def test_regular_cve_is_not_flagged():
    vulns = [{"id": "GHSA-zzzz", "aliases": ["CVE-2023-28155"], "database_specific": {"type": "VULNERABILITY"}}]
    assert _malicious_ids(vulns) == []


def test_missing_database_specific_is_tolerated():
    assert _malicious_ids([{"id": "GHSA-ok"}, {"id": "MAL-1"}]) == ["MAL-1"]


# ------------------------------------------------- exhume metadata exemption


def test_package_homepage_metadata_is_not_egress(tmp_path):
    """A project naming its own homepage in setup.py metadata is normal; only
    runtime egress calls count (the evil-leftpad traps are calls)."""
    (tmp_path / "setup.py").write_text(
        "from setuptools import setup\nsetup(name='x', url='http://my-own-project.example')\n"
    )
    (tmp_path / "pyproject.toml").write_text('[project.urls]\nhomepage = "https://me.example"\n')
    report = exhume(PackageRef("x", Ecosystem.PYPI), _clean_signals(), tmp_path)
    assert report.findings == []


def _clean_signals() -> Signals:
    return Signals(
        last_release=None, deprecation_notice="dead", dependents=0,
        open_cves=0, cve_ids=[], months_dead=30,
    )


# ------------------------------------------------------------ E-06 retry budget


class FlakyProvider(FixtureProvider):
    """Fails the first lookup (the 'registry timeout'), succeeds on retry."""

    def __init__(self) -> None:
        super().__init__()
        self.calls = 0

    def lookup(self, ref):
        self.calls += 1
        if self.calls == 1:
            raise ProviderError("registry timed out")
        return super().lookup(ref)


class DeadProvider(FixtureProvider):
    """Never recovers — the dependency-down box after the retry budget."""

    def lookup(self, ref):
        raise ProviderError("registry down")


def test_e06_timeout_retry_then_success(sandbox, runs_root):
    """E-06's retry half: one transient outage must NOT kill the séance."""
    workflow = make_workflow("docopt", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: True)
    workflow.provider = FlakyProvider()
    result = workflow.run()
    assert result.status == "safe-to-fork"
    kinds = [e["kind"] for e in workflow.ledger.entries()]
    assert "dependency.retry" in kinds  # the outage is on the record


def test_e06_exhausted_budget_pauses_and_ships_nothing(sandbox, runs_root):
    """E-06's give-up half: retry once, then the dependency-down box — and the
    ledger shows both the retry and the give-up."""
    workflow = make_workflow("docopt", Ecosystem.PYPI, sandbox, runs_root)
    workflow.provider = DeadProvider()
    result = workflow.run()
    assert result.status == "unavailable"
    assert result.survivor is None
    kinds = [e["kind"] for e in workflow.ledger.entries()]
    assert kinds.count("dependency.retry") == 1  # budget 2 = one retry
    assert "dependency.down" in kinds


def test_ledger_verify_catches_reordering(sandbox, runs_root):
    """Provenance tightness: the chain binds ORDER too — swapping two entries
    breaks verification even if payloads are untouched."""
    workflow = make_workflow("evil-leftpad", Ecosystem.NPM, sandbox, runs_root)
    workflow.run()
    entries = workflow.ledger.entries()
    assert len(entries) >= 4
    entries[1], entries[2] = entries[2], entries[1]
    workflow.ledger.path.write_text(
        "".join(json.dumps(e, sort_keys=True, separators=(",", ":")) + "\n" for e in entries)
    )
    assert not workflow.ledger.verify()
