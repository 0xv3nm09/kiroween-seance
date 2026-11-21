"""The standing watch — FR-12: resurrection as prevention.

A persistent job that watches a dependency list (a lockfile, in practice) for
packages that just went DEAD. Detection is stateful: a state file records what
the watch last saw per package; a package observed alive and later dead is a
"newly-dead" transition — the watch stages its revival (a staged run entry +
notification event) before the next CVE lands.

Demo mode: the watched names resolve through the same SignalProvider as the
séances; `--once` runs a single sweep. The scheduled/looping variant is the
same sweep on an interval — Kiro Crew persistence owns the 24/7 story.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from seance.events import Event, EventBus
from seance.models import Ecosystem, PackageRef
from seance.signals import SignalProvider

WATCHLIST_PATH = Path(__file__).resolve().parents[2] / "fixtures" / "watchlist.json"


@dataclass(frozen=True)
class WatchFinding:
    name: str
    ecosystem: str
    state: str  # "newly-dead" | "still-dead" | "alive"
    staged_run: str | None = None  # staged run id, when newly-dead
    blast_radius: int = 0
    note: str = ""


@dataclass
class WatchReport:
    swept_at: str
    findings: list[WatchFinding] = field(default_factory=list)

    @property
    def newly_dead(self) -> list[WatchFinding]:
        return [f for f in self.findings if f.state == "newly-dead"]

    def as_dict(self) -> dict[str, Any]:
        return {
            "swept_at": self.swept_at,
            "findings": [
                {"name": f.name, "ecosystem": f.ecosystem, "state": f.state,
                 "staged_run": f.staged_run, "blast_radius": f.blast_radius,
                 "note": f.note}
                for f in self.findings
            ],
        }


def default_watchlist() -> list[dict[str, str]]:
    return json.loads(WATCHLIST_PATH.read_text())["watch"]


class StandingWatch:
    """Watches names, detects the alive→dead transition, stages revivals."""

    def __init__(
        self,
        provider: SignalProvider,
        *,
        state_path: Path,
        bus: EventBus | None = None,
        stage_root: Path | None = None,
        watchlist: list[dict[str, str]] | None = None,
    ) -> None:
        self.provider = provider
        self.state_path = state_path
        self.bus = bus or EventBus()
        self.stage_root = stage_root
        self.watchlist = watchlist if watchlist is not None else default_watchlist()

    # ------------------------------------------------------------------ state

    def _load_state(self) -> dict[str, str]:
        if self.state_path.exists():
            return json.loads(self.state_path.read_text())
        return {}

    def _save_state(self, state: dict[str, str]) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(json.dumps(state, sort_keys=True, indent=1))

    # ------------------------------------------------------------------ staging

    def _stage(self, name: str, ecosystem: str, signals: Any) -> str:
        """Stage a revival: a durable run-ticket the crew picks up. Demo mode
        writes a ticket file; live mode hands it to the scheduler."""
        run_id = f"staged-{name}-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}"
        if self.stage_root is not None:
            self.stage_root.mkdir(parents=True, exist_ok=True)
            (self.stage_root / f"{run_id}.json").write_text(json.dumps({
                "run_id": run_id,
                "target": f"{ecosystem}:{name}",
                "reason": "watched dependency went dead",
                "blast_radius": signals.blast_radius,
                "staged_at": datetime.now(UTC).isoformat(timespec="seconds"),
                "status": "staged",
            }, indent=1))
        return run_id

    # ------------------------------------------------------------------ the sweep

    def sweep(self) -> WatchReport:
        state = self._load_state()
        report = WatchReport(swept_at=datetime.now(UTC).isoformat(timespec="seconds"))
        next_state: dict[str, str] = {}
        for entry in self.watchlist:
            name, eco = entry["name"], entry.get("ecosystem", "pypi")
            try:
                signals = self.provider.lookup(PackageRef(name, Ecosystem(eco)))
            except Exception as exc:  # noqa: BLE001 — the watch never dies with the registry
                report.findings.append(WatchFinding(
                    name=name, ecosystem=eco, state="alive",
                    note=f"lookup unavailable ({exc}); will retry next sweep",
                ))
                next_state[name] = state.get(name, "unknown")
                continue
            if signals.alive:
                next_state[name] = "alive"
                report.findings.append(WatchFinding(
                    name=name, ecosystem=eco, state="alive",
                    note="alive — nothing to do",
                ))
                continue
            blast = signals.blast_radius
            was = state.get(name, "unknown")
            if was == "alive":
                # THE transition: it was alive at the last sweep, dead now.
                run_id = self._stage(name, eco, signals)
                self.bus.emit(Event(
                    run_id=run_id, kind="watch.newly-dead", seat="standing-watch",
                    message=f"{name} just went dead (blast radius {blast:,}) — revival staged",
                    data={"target": f"{eco}:{name}", "blast_radius": blast},
                ))
                report.findings.append(WatchFinding(
                    name=name, ecosystem=eco, state="newly-dead",
                    staged_run=run_id, blast_radius=blast,
                    note="transition detected — revival staged",
                ))
            else:
                report.findings.append(WatchFinding(
                    name=name, ecosystem=eco, state="still-dead",
                    blast_radius=blast,
                    note="already dead at the last sweep" if was == "dead" else "no prior observation",
                ))
            next_state[name] = "dead"
        self._save_state(next_state)
        return report
