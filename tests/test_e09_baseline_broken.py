"""E-09 — broken baseline ⇒ INCONCLUSIVE, never a false safe (fail-case catalog:
"Baseline suite fails on BOTH old + revived").

Simulated by a capture bug: the stored oracle outputs are corrupted, so the
corpse can no longer reproduce them. Every candidate must become INCONCLUSIVE
and nothing may ship — even though the candidates themselves are fine.
"""

from __future__ import annotations

import pytest

import seance.seats.archaeologist as arch_module
from seance.models import Ecosystem, OracleSpec, Verdict
from tests.conftest import make_workflow


@pytest.fixture
def poisoned_capture(monkeypatch):
    """Wrap the real capture and corrupt the stored old_outputs (a lying oracle)."""
    real = arch_module.capture_oracle

    def fake(harness, corpse_tree, sandbox, n_examples, **kwargs):
        oracle: OracleSpec = real(harness, corpse_tree, sandbox, n_examples)
        corrupted = [
            dict(o, ok=not o["ok"], out="CORRUPTED") if o["ok"] else dict(o, err={"type": "LIED", "msg": "x"})
            for o in oracle.old_outputs
        ]
        return OracleSpec(
            corpus_id=oracle.corpus_id,
            inputs=oracle.inputs,
            old_outputs=corrupted,
            normalizer=oracle.normalizer,
        )

    monkeypatch.setattr(arch_module, "capture_oracle", fake)


def test_e09_poisoned_oracle_is_inconclusive(sandbox, runs_root, poisoned_capture):
    result = make_workflow(
        "docopt", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: True
    ).run()

    assert result.status == "inconclusive"
    assert result.verdict is Verdict.INCONCLUSIVE
    assert result.survivor is None
    assert result.pr_path is None  # nothing ships on an unprovable base
    for card in result.scorecards.values():
        assert card.baseline_ok is False
        assert card.identical_pct < 0.98  # the "divergences" are the corruption


def test_e09_ledger_says_why(sandbox, runs_root, poisoned_capture):
    import json

    result = make_workflow(
        "docopt", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: True
    ).run()
    entries = [json.loads(line) for line in (result.run_dir / "ledger.jsonl").read_text().splitlines() if line]
    shelved = [e for e in entries if e["kind"] == "gate.shelved"]
    assert shelved and shelved[0]["detail"]["verdict"] == "INCONCLUSIVE"
    # the scorecards still measured honestly
    scorecards = [e for e in entries if e["kind"] == "coroner.scorecard"]
    assert len(scorecards) == 3
