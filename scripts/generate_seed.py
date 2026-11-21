#!/usr/bin/env python3
"""Generate console/data/seed.json — the static-snapshot the Console falls
back to when no live engine is present (GitHub Pages / cold-start judges).

The seed is REAL data: it runs four fresh headless séances (cold-open refusal,
declined consent, docopt revival, request runtime-jump) plus the graveyard
catalog, and snapshots them in the exact API shape the UI already renders.
Regenerate:  uv run python scripts/generate_seed.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from seance.crew.workflow import ReviveWorkflow  # noqa: E402
from seance.models import Ecosystem  # noqa: E402
from seance.sandbox.dummy import DummySandbox  # noqa: E402
from seance.signals.fixtures import FixtureProvider  # noqa: E402

N_EXAMPLES = 8
OUT = REPO / "console" / "data" / "seed.json"


def _snapshot(result) -> dict:
    """Same shape as GET /api/runs/{id} — the UI renders it unchanged."""
    cards = [
        {
            "candidate": name,
            "identical_pct": card.identical_pct,
            "api_diff": len(card.api_diff),
            "examples": card.examples,
            "containment": card.containment.summary(),
            "notes": card.notes,
        }
        for name, card in result.scorecards.items()
    ]
    return {
        "run_id": result.run_id,
        "target": result.ref.key(),
        "state": "Done",
        "consent_pending": False,
        "result": result.as_dict(),
        "scorecards": cards,
    }


def _run(name: str, eco: Ecosystem, consent: bool) -> dict:
    workflow = ReviveWorkflow(
        name, eco,
        sandbox=DummySandbox(),
        consent=lambda s, c: consent,
        n_examples=N_EXAMPLES,
        runs_root=REPO / "scripts" / ".seed-runs",
    )
    return _snapshot(workflow.run())


def main() -> int:
    catalog = FixtureProvider().catalog()
    runs = [
        _run("evil-leftpad", Ecosystem.NPM, consent=False),   # refused — the cold open
        _run("docopt", Ecosystem.PYPI, consent=False),        # declined — nothing ships
        _run("docopt", Ecosystem.PYPI, consent=True),         # revived with proof
        _run("request", Ecosystem.NPM, consent=True),         # runtime jump on Node 26
    ]
    seed = {
        "generated": "captured from real headless runs — regenerate with scripts/generate_seed.py",
        "catalog": catalog,
        "runs": runs,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(seed, indent=1))
    statuses = [r["result"]["status"] for r in runs]
    print(f"seed written: {OUT}")
    print(f"runs: {list(zip([r['result']['target'] for r in runs], statuses, strict=True))}")
    expected = ["refused", "declined", "safe-to-fork", "safe-to-fork"]
    if statuses != expected:
        print(f"UNEXPECTED statuses: {statuses} != {expected}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
