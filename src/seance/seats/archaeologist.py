"""The Archaeologist — excavates the corpse and captures the behaviour oracle.

Demo mode: choices scripted, artifacts real. The oracle capture runs the
*corpse itself* inside the sandbox — the first and only time the old code
executes, under canaries and limits, with a containment receipt checked before
anything proceeds.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from seance.events import Event, EventBus
from seance.models import OracleSpec, PackageRef, Signals
from seance.oracle.differential import Harness, capture_oracle
from seance.seats import ARCHAEOLOGIST


@dataclass(frozen=True)
class ExcavationReport:
    """What the Archaeologist hands the Surgeon (in-proc handoff)."""

    ref: PackageRef
    era: str
    surface_note: str
    oracle: OracleSpec


class Archaeologist:
    seat = ARCHAEOLOGIST

    def __init__(self, bus: EventBus, run_id: str) -> None:
        self.bus = bus
        self.run_id = run_id

    def _say(self, message: str, **data) -> None:
        self.bus.emit(
            Event(run_id=self.run_id, kind="seat.archaeologist", seat=self.seat.name,
                  message=message, data=data)
        )

    def excavate(
        self,
        ref: PackageRef,
        signals: Signals,
        harness: Harness,
        sandbox: Any,  # noqa: ANN401 — Sandbox protocol
        n_examples: int,
        dep_env: dict[str, str] | None = None,
    ) -> ExcavationReport:
        self._say(
            f"Reading {ref.name} {harness.manifest.get('note', '')}".strip()[:400],
            dependents=signals.dependents,
            months_dead=signals.months_dead,
        )
        oracle = capture_oracle(harness, harness.corpse_dir, sandbox, n_examples, dep_env=dep_env)
        self._say(
            f"Behaviour oracle captured: {len(oracle.inputs)} deterministic inputs, "
            f"corpus {oracle.corpus_id}, normalizer {oracle.normalizer}",
            corpus_id=oracle.corpus_id,
            inputs=len(oracle.inputs),
        )
        surface = ", ".join(harness.public_modules)
        report = ExcavationReport(
            ref=ref,
            era=f"last published {signals.last_release} · {signals.months_dead} months dead",
            surface_note=f"oracle surface: {harness.manifest['entry']} via {surface}",
            oracle=oracle,
        )
        self._say(f"Handing the Surgeon the oracle ({report.era}; {report.surface_note})")
        return report
