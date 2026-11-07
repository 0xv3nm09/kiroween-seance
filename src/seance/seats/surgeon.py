"""The Surgeon — materializes candidate revivals, each in its own tree (FR-04).

Demo mode: the candidate *strategies* come from the target harness (scripted
model choices); materialization is real — a fresh copy of the corpse per
candidate, the strategy patch applied, ready for the sandbox. In live mode a
model-backed Surgeon produces the same artifact: a tree + a claim.
"""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

from seance.events import Event, EventBus
from seance.models import Candidate
from seance.oracle.differential import Harness
from seance.seats import SURGEON


@dataclass(frozen=True)
class OperativePlan:
    candidates: list[Candidate]
    round_no: int


class Surgeon:
    seat = SURGEON

    def __init__(self, bus: EventBus, run_id: str) -> None:
        self.bus = bus
        self.run_id = run_id

    def _say(self, message: str, **data) -> None:
        self.bus.emit(
            Event(run_id=self.run_id, kind="seat.surgeon", seat=self.seat.name,
                  message=message, data=data)
        )

    def operate(
        self,
        corpse_dir: Path,
        harness: Harness,
        workdir: Path,
        round_no: int = 1,
    ) -> OperativePlan:
        candidates: list[Candidate] = []
        specs = harness.manifest["candidates"]
        self._say(
            f"Preparing {len(specs)} candidate revivals (round {round_no}) — never one.",
            strategies=[s["strategy"] for s in specs],
        )
        for spec in specs:
            branch = spec.get("branch") or f"{spec['name']}-{_slug(spec['strategy'])}"
            tree = workdir / "candidates" / branch.replace("/", "_")
            if tree.exists():
                shutil.rmtree(tree)
            shutil.copytree(corpse_dir, tree,
                            ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"))
            patch_file = harness.dir / spec["dir"] / "patch.py"
            manifest_file = harness.dir / spec["dir"] / "manifest.json"
            claim = spec["claim"]
            if patch_file.exists():
                _apply_patch(patch_file, tree)
                claim_manifest = json.loads(manifest_file.read_text())
                claim = claim_manifest.get("claim", claim)
            candidates.append(
                Candidate(
                    name=spec["name"],
                    branch=branch,
                    strategy=spec["strategy"],
                    claim=claim,
                    tree=str(tree),
                )
            )
            self._say(f"Materialized {branch} — {spec['strategy']}", branch=branch)
        return OperativePlan(candidates=candidates, round_no=round_no)


def _slug(strategy: str) -> str:
    return strategy.replace("+", "-").replace(" ", "-").lower()


def _apply_patch(patch_file: Path, tree: Path) -> None:
    """Run a strategy patch against a candidate tree. Fixture code, trusted —
    but executed as a module (never a shell), and only inside the run workdir."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        f"seance_patch_{patch_file.parent.name}", patch_file
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # fixture code, trusted loader
    module.apply(tree)
