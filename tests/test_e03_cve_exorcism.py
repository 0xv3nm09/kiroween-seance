"""E-03 — CVE exorcism (FR-07): the patch must close the vulnerable path and
change NOTHING else — proven by differential PBT with an allow-listed payload
class.

The fixture corpse `mathbox` carries fixture advisory CVE-2026-00042: eval()
with emptied builtins, escapeable via attribute introspection. Three candidates:
  a  decimal-precision   — 'more precise': changes results → killed
  b  blacklist-filter    — blocks '__import__' only, keeps eval: 100% identical
                           to the corpse (payloads still work!) → the gate
                           refuses it because the vulnerable path is UNCHANGED
  c  ast-exorcist        — strict AST walk: clean surface byte-identical,
                           every payload rejected → SAFE_TO_FORK
"""

from __future__ import annotations

from seance.gate import verdict
from seance.models import Ecosystem, Verdict
from tests.conftest import make_workflow


def _run(sandbox, runs_root):
    workflow = make_workflow("mathbox", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: True)
    return workflow.run()


def test_e03_exorcist_survives_with_cve_closed(sandbox, runs_root):
    result = _run(sandbox, runs_root)
    assert result.survivor == "candidate/c"
    assert result.status == "safe-to-fork"
    card = result.scorecards["candidate/c"]
    assert card.identical_pct == 1.0  # intended fixes count as preserved
    assert card.api_diff == []
    assert card.cve_closed is True


def test_e03_clean_surface_is_byte_identical(sandbox, runs_root):
    """Isolation proof: EVERY divergence of the survivor is on the payload
    class. Not one clean input changed."""
    result = _run(sandbox, runs_root)
    card = result.scorecards["candidate/c"]
    assert card.divergences == []
    assert card.intended_fixes
    for div in card.intended_fixes:
        assert div.input["malicious"] is True
        assert div.classification == "intended-fix"


def test_e03_blacklist_candidate_refused_cve_still_reachable(sandbox, runs_root):
    """The beat: a candidate that changes NOTHING (100% identical) still fails,
    because a claimed CVE fix must close the vulnerable path."""
    result = _run(sandbox, runs_root)
    b = result.scorecards["candidate/b"]
    assert b.identical_pct == 1.0
    assert b.api_diff == []
    assert b.cve_closed is False
    assert verdict(b) is Verdict.NEEDS_CHANGES
    assert result.survivor != "candidate/b"


def test_e03_precision_rewrite_killed(sandbox, runs_root):
    result = _run(sandbox, runs_root)
    a = result.scorecards["candidate/a"]
    assert a.identical_pct < 0.98  # Decimal reprs leak into observable output
    assert verdict(a) is Verdict.NEEDS_CHANGES


def test_e03_evidence_pr_documents_the_closure(sandbox, runs_root):
    result = _run(sandbox, runs_root)
    pr = result.pr_path.read_text()
    assert "**CLOSED**" in pr
    assert "intended-fix" in pr
