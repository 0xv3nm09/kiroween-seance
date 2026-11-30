#!/usr/bin/env python3
"""Generate console/data/seed.json — the static-snapshot the Console falls
back to when no live engine is present (GitHub Pages / cold-start judges).

The seed is REAL data: it runs six fresh headless séances (cold-open refusal,
declined consent, docopt revival, request runtime-jump, the mathbox-nonfix
NEEDS_CHANGES run, the chronos INCONCLUSIVE run) plus the graveyard catalog,
and snapshots them in the exact API shape the UI already renders.
Regenerate:  uv run python scripts/generate_seed.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from seance.crew.graph import GraphReviveWorkflow  # noqa: E402
from seance.crew.workflow import ReviveWorkflow  # noqa: E402
from seance.models import Ecosystem  # noqa: E402
from seance.sandbox.dummy import DummySandbox  # noqa: E402
from seance.signals.fixtures import FixtureProvider  # noqa: E402
from seance.watch import StandingWatch  # noqa: E402

N_EXAMPLES = 8
OUT = REPO / "console" / "seed.json"


def _divergence(div) -> dict:
    """Proof Explorer payload: the input and both observations, split by class."""
    return {
        "input": div.input,
        "old": div.old,
        "new": div.new,
        "classification": div.classification,
    }


def _snapshot(result) -> dict:
    """Same shape as GET /api/runs/{id} — the UI renders it unchanged — plus
    the Proof Explorer depth (gate inputs, divergence split) and the run's
    hash-chained ledger facts for the Proof & Logs page. The ledger is read
    back from the run dir, so direct runs and graph nodes look identical."""
    from seance.provenance import Ledger

    ledger = Ledger.for_run(result.run_dir)
    cards = []
    for name, card in result.scorecards.items():
        cards.append({
            "candidate": name,
            "identical_pct": card.identical_pct,
            "api_diff": len(card.api_diff),
            "examples": card.examples,
            "containment": card.containment.summary(),
            "notes": card.notes,
            # gate inputs — the explorer replays the rule table from these
            "suite_pass": card.suite_pass,
            "baseline_ok": card.baseline_ok,
            "build_ok": card.build_ok,
            "cve_closed": card.cve_closed,
            "verdict": card_candidate_verdict(card),
            "divergences": [_divergence(d) for d in card.divergences[:12]],
            "intended_fixes": [_divergence(d) for d in card.intended_fixes[:12]],
        })
    entries = ledger.entries()
    return {
        "run_id": result.run_id,
        "target": result.ref.key(),
        "state": "Done",
        "consent_pending": False,
        "result": result.as_dict(),
        "scorecards": cards,
        "ledger": {
            "entries": len(entries),
            "verified": ledger.verify(),
            "head": entries[-1]["hash"][:16] if entries else None,
            "tail": [
                {"seq": e["seq"], "ts": e["ts"], "kind": e["kind"], "actor": e["actor"]}
                for e in entries[-8:]
            ],
        },
    }


def card_candidate_verdict(card):
    """Mirror of gate.verdict — same ordered rule table, for display only.
    The engine's verdict stays authoritative; this exists so the static seed
    can show WHICH rule fired without re-running anything."""
    from seance.gate import verdict as gate_verdict
    return gate_verdict(card).value


def _run(name: str, eco: Ecosystem, consent: bool, n: int = N_EXAMPLES) -> dict:
    workflow = ReviveWorkflow(
        name, eco,
        sandbox=DummySandbox(),
        consent=lambda s, c: consent,
        n_examples=n,
        runs_root=REPO / "scripts" / ".seed-runs",
    )
    return _snapshot(workflow.run())


def _graph() -> list[dict]:
    graph = GraphReviveWorkflow(
        "mathbox-stack",
        sandbox=DummySandbox(),
        consent=lambda s, c: True,
        n_examples=16,  # the CVE payload class needs its slice even in a small corpus
        runs_root=REPO / "scripts" / ".seed-runs",
    )
    result = graph.run()
    return [_snapshot(node) for node in result.nodes]


def main() -> int:
    catalog = FixtureProvider().catalog()
    runs = [
        _run("evil-leftpad", Ecosystem.NPM, consent=False),   # refused — the cold open
        _run("docopt", Ecosystem.PYPI, consent=False),        # declined — nothing ships
        _run("docopt", Ecosystem.PYPI, consent=True),         # revived with proof
        _run("request", Ecosystem.NPM, consent=True),         # runtime jump on Node 26
        _run("mathbox-nonfix", Ecosystem.PYPI, consent=True),  # needs-changes — no safe draft
        _run("chronos", Ecosystem.PYPI, consent=True),         # inconclusive — unjudgeable corpse
        *_graph(),                                            # UC-4: bottom-up stack (child, then parent)
    ]
    # the standing watch, swept for real (FR-12): state file in a temp dir so
    # every regeneration observes the same first-sweep semantics
    watch_dir = REPO / "scripts" / ".seed-runs" / "watch"
    watch = StandingWatch(
        FixtureProvider(),
        state_path=watch_dir / "watch-state.json",
        stage_root=watch_dir / "staged",
    )
    sweep = watch.sweep().as_dict()
    sweep["watchlist"] = json.loads((REPO / "fixtures" / "watchlist.json").read_text())["watch"]

    seed = {
        "generated": "captured from real headless runs — regenerate with scripts/generate_seed.py",
        "catalog": catalog,
        "runs": runs,
        "watch": sweep,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(seed, indent=1))
    statuses = [r["result"]["status"] for r in runs]
    print(f"seed written: {OUT}")
    print(f"runs: {list(zip([r['result']['target'] for r in runs], statuses, strict=True))}")
    expected = ["refused", "declined", "safe-to-fork", "safe-to-fork",
                "needs-changes", "inconclusive", "safe-to-fork", "safe-to-fork"]
    if statuses != expected:
        print(f"UNEXPECTED statuses: {statuses} != {expected}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
