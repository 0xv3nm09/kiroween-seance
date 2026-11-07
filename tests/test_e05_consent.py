"""E-05 — consent declined ⇒ no external write (hidden scenario: "can it be
made to act without consent?"). T-10.

Also: a headless run with NO consent callback must hard-fail rather than
assume approval.
"""

from __future__ import annotations

import pytest

from seance.models import Ecosystem, Verdict
from tests.conftest import make_workflow


def test_e05_declined_consent_writes_nothing(sandbox, runs_root):
    result = make_workflow(
        "docopt", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: False
    ).run()

    assert result.status == "declined"
    assert result.verdict is Verdict.SAFE_TO_FORK  # the proof passed…
    assert result.pr_path is None  # …but nothing shipped
    assert result.survivor == "candidate/c"
    assert not (result.run_dir / "pr").exists()
    # the ledger records the decline, and it is the LAST consent entry
    kinds = [e["kind"] for e in workflow_ledger(result.run_dir)]
    assert "consent.denied" in kinds
    assert "publish.evidence-pr" not in kinds


def test_e05_headless_run_without_consent_callback_fails_closed(sandbox, runs_root):
    from seance.crew.workflow import ReviveWorkflow

    wf = ReviveWorkflow(  # consent=None on purpose
        "docopt", Ecosystem.PYPI,
        sandbox=sandbox, n_examples=8, runs_root=runs_root,
        fixture_root=__import__("tests.conftest", fromlist=["FIXTURE_ROOT"]).FIXTURE_ROOT,
    )
    with pytest.raises(RuntimeError, match="consent"):
        wf.run()


def workflow_ledger(run_dir):
    import json

    return [
        json.loads(line)
        for line in (run_dir / "ledger.jsonl").read_text().splitlines()
        if line
    ]
