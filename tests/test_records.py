"""Committed records must always match reality (Mandate/Airlock standard):
benchmarks/latest.json and evidence/ are generated from live runs and must
stay internally consistent — headline metrics vs rows, stats vs summary,
UC packs complete."""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def _load(p: str):
    return json.loads((REPO / p).read_text())


def test_benchmark_latest_is_consistent():
    latest = _load("benchmarks/latest.json")
    assert latest["all_ok"] is True
    rows = latest["rows"]
    assert latest["metrics"]["benchmarks"] == len(rows)
    for metric, pred in [
        ("safe_to_fork", lambda r: r["got"] == "safe-to-fork"),
        ("refused", lambda r: r["got"] == "refused"),
        ("declined", lambda r: r["got"] == "declined"),
    ]:
        assert latest["metrics"][metric] == sum(1 for r in rows if pred(r)), metric
    assert latest["metrics"]["ledger_chains_verified"] == sum(1 for r in rows if r["ledger_verified"])
    assert all(r["ledger_verified"] for r in rows), "every recorded ledger must verify"


def test_evidence_stats_match_runs_summary():
    stats = _load("evidence/stats.json")
    summary = _load("evidence/runs-summary.json")
    assert stats["seances_recorded"] == len(summary)
    assert stats["all_ok"] is True
    assert stats["generated_at"]  # always stamped


def test_usecase_packs_complete_and_real():
    uc_dir = REPO / "evidence" / "usecases"
    packs = sorted(p.name for p in uc_dir.glob("UC-*.json"))
    assert len(packs) >= 8
    refused = json.loads((uc_dir / "UC-08.json").read_text())
    assert refused["outcome"] == "ok"
    run = refused["runs"][0]
    assert run["status"] == "refused" and run["sandbox_executions"] == 0
    exorcism = json.loads((uc_dir / "UC-02.json").read_text())
    assert exorcism["runs"][0]["survivor"] == "candidate/c"


def test_system_card_matches_shipped_reality():
    card = (REPO / "SYSTEM_CARD.md").read_text()
    for marker in ("gate.py", "SHA-256 hash chain", "empty execution log",
                   "INCONCLUSIVE", "Seat"):
        assert marker in card, f"system card must mention: {marker}"


def test_usecase_index_covers_every_pack():
    """evidence/UC-INDEX.md must reference every pack file, and every UC the
    console's Use Cases page shows must be resolvable somewhere in the index."""
    index = (REPO / "evidence" / "UC-INDEX.md").read_text()
    packs = sorted(p.name for p in (REPO / "evidence" / "usecases").glob("UC-*.json"))
    assert len(packs) >= 9  # incl. UC-09 cross-ecosystem pointer pack
    for pack in packs:
        assert pack.split(".")[0] in index, f"{pack} not indexed"
    for uc in range(1, 9):  # the console's Use Cases page shows UC-1..UC-8
        assert f"UC-{uc}" in index
