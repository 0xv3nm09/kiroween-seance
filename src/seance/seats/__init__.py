"""The crew seats — Zone 2 (the agentic multi-seat crew).

The seats do *language* work: the Archaeologist reads the dead code and its era,
the Surgeon writes candidate revivals, the Coroner renders measured results into
scorecards and prose. None of them decides what ships — `gate.verdict` does.

Two implementations share one protocol:
  - ScriptedSeat (demo mode, FR-13): deterministic choices — the model's
    *choices* are scripted from the fixture harness, but every artifact is
    real: candidates are really materialized, really sandboxed, really scored.
  - ModelSeat (live mode): same protocol, LLM-backed. Not built yet; the
    protocol is the contract that keeps the swap surgical.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SeatInfo:
    name: str
    role: str
    tools: tuple[str, ...]
    description: str


ARCHAEOLOGIST = SeatInfo(
    name="The Archaeologist",
    role="maps",
    tools=("registry-read", "fs-read", "oracle-capture"),
    description="Reads the dead code, its tests, its era. Extracts the behaviour that must survive (FR-03).",
)
SURGEON = SeatInfo(
    name="The Surgeon",
    role="fixes",
    tools=("fs-write-branch", "patch"),
    description="Modernizes build + runtime, patches CVEs. Writes 3 candidate revivals, never one (FR-04).",
)
CORONER = SeatInfo(
    name="The Coroner",
    role="proves",
    tools=("sandbox-run", "hypothesis", "read-only"),
    description="Replays the oracle corpus against every candidate and rules each preserved or not (FR-05).",
)

CREW: tuple[SeatInfo, ...] = (ARCHAEOLOGIST, SURGEON, CORONER)
