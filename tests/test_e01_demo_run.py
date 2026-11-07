"""E-01 — dummy-mode run on the vendored corpse: survivor + scorecard + evidence PR (FR-13).

Also T-04 (three candidates, isolated trees), T-11 (evidence PR carries the
four artifacts), and ledger integrity (FR-10 provenance).
"""

from __future__ import annotations

from seance.models import Ecosystem, Verdict
from tests.conftest import make_workflow


def test_e01_full_demo_run(sandbox, runs_root):
    workflow = make_workflow("docopt", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: True)
    result = workflow.run()

    assert result.status == "safe-to-fork"
    assert result.verdict is Verdict.SAFE_TO_FORK
    assert result.survivor == "candidate/c"  # modernize+freeze-api survives
    assert set(result.scorecards) == {"candidate/a", "candidate/b", "candidate/c"}

    # the survivor's numbers, measured not asserted
    survivor = result.scorecards["candidate/c"]
    assert survivor.identical_pct == 1.0
    assert survivor.api_diff == []
    assert survivor.containment.clean
    assert survivor.suite_pass

    # the rewrites die
    assert result.scorecards["candidate/a"].identical_pct < 0.98
    assert result.scorecards["candidate/a"].api_diff  # renamed exception is visible
    assert result.scorecards["candidate/b"].identical_pct < 0.98


def test_e01_three_candidates_in_isolated_trees(sandbox, runs_root):  # T-04
    workflow = make_workflow("docopt", Ecosystem.PYPI, sandbox, runs_root)
    result = workflow.run()
    trees = sorted(p.name for p in (result.run_dir / "candidates").iterdir())
    assert len(trees) == 3
    assert len(set(trees)) == 3  # each candidate has its OWN tree
    # the corpse itself is untouched — the escape-sequence warnings are still there
    corpse = (result.run_dir / "candidates" / trees[0] / "docopt.py").read_text()
    survivor_tree = (
        result.run_dir / "candidates" / "candidate_c-modernize-freeze-api" / "docopt.py"
    )
    assert "re.findall(r'(<\\S*?>)'" in survivor_tree.read_text()  # c fixed the escapes
    assert "re.findall('(<\\S*?>)'" in corpse  # ...which a/b kept


def test_e01_evidence_pr_carries_all_four_artifacts(sandbox, runs_root):  # T-11
    workflow = make_workflow("docopt", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: True)
    result = workflow.run()
    pr = result.pr_path.read_text()
    assert "Resurrection scorecard" in pr
    assert "Divergence table" in pr
    assert "Containment receipt" in pr
    assert "Provenance" in pr
    assert "Approval token" in pr  # FR-10 provenance in the PR body


def test_e01_ledger_is_hash_chained_and_tamper_evident(sandbox, runs_root):
    workflow = make_workflow("docopt", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: True)
    result = workflow.run()
    assert result.status == "safe-to-fork"
    ledger = workflow.ledger
    assert ledger.verify()
    assert {e["kind"] for e in ledger.entries()} >= {
        "intake.signals", "exhume.findings", "coroner.scorecard",
        "gate.verdict", "consent.granted", "publish.evidence-pr",
    }
    # tamper with the first entry's payload → the chain breaks
    entries = ledger.entries()
    entries[0]["detail"]["tampered"] = True
    import json

    ledger.path.write_text("".join(json.dumps(e, sort_keys=True, separators=(",", ":")) + "\n" for e in entries))
    assert not ledger.verify()


def test_e01_run_is_reproducible(sandbox, runs_root):
    """Same corpus + deterministic gate ⇒ same survivor, every run (T-06 repro)."""
    results = []
    for _ in range(2):
        wf = make_workflow("docopt", Ecosystem.PYPI, sandbox, runs_root / f"r{len(results)}",
                           consent=lambda s, c: True)
        results.append(wf.run())
    assert results[0].survivor == results[1].survivor == "candidate/c"
    assert results[0].status == results[1].status
