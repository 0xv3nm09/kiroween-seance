"""The Coroner — proves each candidate preserved or not (FR-05).

Runs the oracle corpus against every candidate inside the sandbox, then renders
the measurements into Scorecards. The Coroner never edits results: what the
sandbox measured is what the scorecard says. The verdict is not the Coroner's
to give — `gate.verdict` computes it from these numbers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from seance.events import Event, EventBus
from seance.models import Candidate, OracleSpec, Scorecard
from seance.oracle.differential import Harness, Score, score_candidate
from seance.seats import CORONER


class Coroner:
    seat = CORONER

    def __init__(self, bus: EventBus, run_id: str) -> None:
        self.bus = bus
        self.run_id = run_id

    def _say(self, message: str, **data) -> None:
        self.bus.emit(
            Event(run_id=self.run_id, kind="seat.coroner", seat=self.seat.name,
                  message=message, data=data)
        )

    def prove(
        self,
        oracle: OracleSpec,
        candidates: list[Candidate],
        corpse_tree: Path,
        harness: Harness,
        sandbox: Any,  # noqa: ANN401 — Sandbox protocol
        workdir: Path,
        dep_env: dict[str, str] | None = None,
        baseline_env: dict[str, str] | None = None,
    ) -> dict[str, Scorecard]:
        self._say(
            f"Replaying corpus {oracle.corpus_id} ({len(oracle.inputs)} inputs) "
            f"against {len(candidates)} candidates — in their own sandboxes.",
            corpus_id=oracle.corpus_id,
        )
        scorecards: dict[str, Scorecard] = {}
        for candidate in candidates:
            score: Score = score_candidate(
                oracle, harness, candidate, corpse_tree, sandbox, workdir,
                dep_env=dep_env, baseline_env=baseline_env,
            )
            card = Scorecard(
                candidate=candidate.name,
                suite_pass=score.build_ok and score.baseline_ok,
                identical_pct=round(score.identical_pct, 4),
                api_diff=score.api_changes,
                examples=score.examples,
                divergences=score.divergences[:10],
                intended_fixes=score.intended_fixes[:10],
                containment=score.containment,
                baseline_ok=score.baseline_ok,
                build_ok=score.build_ok,
                cve_closed=score.cve_closed,
                notes="; ".join(score.errors[:3]),
            )
            scorecards[candidate.name] = card
            cve_note = ""
            if card.cve_closed is not None:
                cve_note = " · vulnerable path CLOSED" if card.cve_closed else " · CVE STILL REACHABLE"
            self._say(
                f"{candidate.name}: {card.identical_pct:.1%} identical over "
                f"{card.examples} inputs · api_diff={len(card.api_diff)}{cve_note} · "
                f"containment {card.containment.summary()}",
                candidate=candidate.name,
                identical_pct=card.identical_pct,
                divergences=len(score.divergences),
                cve_closed=card.cve_closed,
            )
        return scorecards
