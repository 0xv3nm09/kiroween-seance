"""E-04 — runtime-jump revival (FR-08): the corpse survives on the modern
runtime, proven by oracle replay.

`request@2.88.2` shipped in the Node 0.10/4 era with a `safe-buffer` shim for
pre-4.5 runtimes. On Node 26 the three candidates:
  a  promise-rewrite          — changes the body contract everywhere → killed
  b  urlsearchparams-encode   — "platform primitive" query encoding: flattens
                                array params (a=x&a=y instead of a[0]=x&a[1]=y)
                                and re-encodes spaces → killed by PBT
  c  retire-safe-buffer-shim  — the actual runtime-jump fix: the obsolete shim
                                retires, engines declared, every observable
                                HTTP byte frozen → SAFE_TO_FORK
"""

from __future__ import annotations

from pathlib import Path

from seance.models import Ecosystem, Verdict
from tests.conftest import make_workflow


def _run(sandbox, runs_root):
    workflow = make_workflow("request", Ecosystem.NPM, sandbox, runs_root, consent=lambda s, c: True)
    return workflow.run()


def test_e04_runtime_jump_survivor(sandbox, runs_root):
    result = _run(sandbox, runs_root)
    assert result.status == "safe-to-fork"
    assert result.survivor == "candidate/c"
    card = result.scorecards["candidate/c"]
    assert card.identical_pct == 1.0
    assert card.divergences == []
    assert card.containment.clean
    assert result.verdict is Verdict.SAFE_TO_FORK


def test_e04_shim_is_really_retired(sandbox, runs_root):
    """The fix must be real code, not a claim: zero `safe-buffer` requires
    remain in the survivor tree."""
    result = _run(sandbox, runs_root)
    survivor = Path(result.run_dir) / "candidates" / "candidate_c-retire-safe-buffer-shim"
    shims = sum(
        text.count("safe-buffer').Buffer")
        for text in (p.read_text() for p in (survivor / "node_modules" / "request").rglob("*.js"))
    )
    assert shims == 0
    corpse = Path(result.run_dir) / "candidates" / "candidate_a-promise-rewrite"
    assert sum(
        text.count("safe-buffer').Buffer")
        for text in (p.read_text() for p in (corpse / "node_modules" / "request").rglob("*.js"))
    ) >= 4  # the untouched candidates still carry the era's shim


def test_e04_promise_rewrite_killed_everywhere(sandbox, runs_root):
    result = _run(sandbox, runs_root)
    a = result.scorecards["candidate/a"]
    assert a.identical_pct < 0.98  # the {status, body} wrapper diverges on every response


def test_e04_query_encoding_sneak_is_caught(sandbox, runs_root):
    """The reviewer-favourite scenario: a 'standard platform primitive' swap
    that silently changes array bracket notation and space encoding. Property
    testing catches exactly those inputs; nothing else diverges."""
    result = _run(sandbox, runs_root)
    b = result.scorecards["candidate/b"]
    assert b.identical_pct < 0.98
    assert b.api_diff == []  # caught by BEHAVIOUR, not by any API diff
    assert b.divergences
    for div in b.divergences:
        old_raw = div.old["out"]["raw"]
        new_raw = div.new["out"]["raw"]
        assert old_raw != new_raw
        # every divergence is an encoding difference on the same route
        assert old_raw.split("?")[0] == new_raw.split("?")[0]


def test_e04_observations_are_port_free(sandbox, runs_root):
    """The fixture server listens on an ephemeral port; no observation may
    leak it (else cross-run determinism would be luck)."""
    result = _run(sandbox, runs_root)
    for card in result.scorecards.values():
        for div in card.divergences + card.intended_fixes:
            for side in (div.old, div.new):
                assert "127.0.0.1:" not in str(side)
