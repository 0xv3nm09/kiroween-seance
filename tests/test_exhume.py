"""T-14 — the exhume screen catches the booby-trapped corpse and clears the honest one."""

from __future__ import annotations

from pathlib import Path

from seance.exhume import exhume
from seance.models import Ecosystem, PackageRef, Signals

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ROOT = REPO_ROOT / "fixtures" / "packages"


def _signals(**kw) -> Signals:
    defaults = dict(
        last_release=None,
        deprecation_notice=None,
        dependents=0,
        open_cves=0,
        cve_ids=[],
        months_dead=0,
    )
    defaults.update(kw)
    return Signals(**defaults)


def test_evil_leftpad_is_refused():
    ref = PackageRef("evil-leftpad", Ecosystem.NPM)
    signals = _signals(mal_advisories=["MAL-2026-0001"])
    report = exhume(ref, signals, FIXTURE_ROOT / "evil-leftpad")
    assert report.malicious
    kinds = {f.kind for f in report.findings}
    assert "osv-mal" in kinds
    assert "canary-read" in kinds  # it sweeps the planted canary env
    assert any(f.kind.startswith(("egress", "outside-write")) for f in report.findings)


def test_docopt_is_clean():
    ref = PackageRef("docopt", Ecosystem.PYPI)
    signals = _signals(months_dead=149, deprecation_notice="unmaintained since 2014")
    report = exhume(ref, signals, FIXTURE_ROOT / "docopt")
    assert not report.malicious
    assert report.findings == []


def test_comments_are_not_findings(tmp_path: Path):
    (tmp_path / "x.js").write_text("// fetch('https://evil.example') — in a comment\n")
    report = exhume(PackageRef("x", Ecosystem.NPM), _signals(), tmp_path)
    assert report.findings == []
