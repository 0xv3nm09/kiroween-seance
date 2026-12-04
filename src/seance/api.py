"""FastAPI + SSE — the Console's backend (Zone 1).

Runs séances in worker threads, streams every crew event over SSE, and parks
survivors at the consent gate until the operator answers in the Console.

  POST /api/revive                      {name, ecosystem, examples?}
  GET  /api/runs                        all runs
  GET  /api/runs/{id}                   one run: state + result + events
  POST /api/runs/{id}/consent           {approved: bool}  (FR-10)
  GET  /api/events                      SSE stream (all runs; ?run_id= to filter)
  GET  /api/catalog                     the graveyard (blast-radius ranked)
"""

from __future__ import annotations

import asyncio
import json
import threading
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from seance import paths
from seance.crew.workflow import ReviveWorkflow, RunResult
from seance.events import Event, EventBus
from seance.models import Ecosystem
from seance.sandbox.docker import pick_sandbox
from seance.signals.fixtures import FixtureProvider

CONSENT_TIMEOUT_S = 600

CONSOLE_DIR = paths.REPO_ROOT / "console"


class ReviveRequest(BaseModel):
    name: str
    ecosystem: str | None = None  # auto-detected from the graveyard when omitted
    examples: int = 48


class ConsentRequest(BaseModel):
    approved: bool


# ---------------------------------------------------------------- consent broker


@dataclass
class _Pending:
    event: threading.Event = field(default_factory=threading.Event)
    approved: bool | None = None


class ConsentBroker:
    """Bridges the threaded workflow's consent callback to the HTTP API (FR-10)."""

    def __init__(self) -> None:
        self._pending: dict[str, _Pending] = {}
        self._lock = threading.Lock()

    def callback_for(self, run_id: str):
        def consent(_survivor: str, _card: Any) -> bool:  # noqa: ANN401
            pending = _Pending()
            with self._lock:
                self._pending[run_id] = pending
            if not pending.event.wait(timeout=CONSENT_TIMEOUT_S):
                with self._lock:
                    self._pending.pop(run_id, None)
                return False  # timed out == declined; nothing ships
            with self._lock:
                self._pending.pop(run_id, None)
            return bool(pending.approved)

        return consent

    def answer(self, run_id: str, approved: bool) -> bool:
        with self._lock:
            pending = self._pending.get(run_id)
        if pending is None:
            return False
        pending.approved = approved
        pending.event.set()
        return True

    def pending_run(self) -> str | None:
        with self._lock:
            return next(iter(self._pending), None)


# ---------------------------------------------------------------- run manager


class RunManager:
    def __init__(self, bus: EventBus, runs_root: Path | None = None) -> None:
        self.bus = bus
        self.runs_root = runs_root
        self._runs: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def start(
        self,
        name: str,
        ecosystem: str,
        examples: int,
        runs_root: Path | None = None,
    ) -> str:
        provider = FixtureProvider()
        sandbox = pick_sandbox(prefer_docker=False)
        broker = CONSENT  # app-level singleton for simplicity

        # pre-generate the id so the broker callback and HTTP routes agree on it
        pre_id = f"{name}-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"

        def _worker() -> None:
            workflow = ReviveWorkflow(
                name,
                Ecosystem(ecosystem),
                sandbox=sandbox,
                provider=provider,
                bus=self.bus,
                consent=broker.callback_for(pre_id),
                n_examples=examples,
                runs_root=runs_root,
                run_id=pre_id,
            )
            result = workflow.run()
            with self._lock:
                self._runs[workflow.run_id]["result"] = result
                self._runs[workflow.run_id]["state"] = "Done"

        with self._lock:
            self._runs[pre_id] = {"state": "Intake", "result": None, "target": f"{ecosystem}:{name}"}
        threading.Thread(target=_worker, daemon=True).start()
        return pre_id

    def set_state(self, run_id: str, state: str) -> None:
        with self._lock:
            if run_id in self._runs:
                self._runs[run_id]["state"] = state

    def snapshot(self, run_id: str) -> dict[str, Any]:
        with self._lock:
            run = self._runs.get(run_id)
        if run is None:
            disk = self._disk_snapshots().get(run_id)
            if disk is None:
                raise HTTPException(404, f"unknown run {run_id}")
            return disk
        result: RunResult | None = run.get("result")
        return {
            "run_id": run_id,
            "target": run.get("target"),
            "state": run.get("state"),
            "consent_pending": CONSENT.pending_run() == run_id,
            "result": result.as_dict() if result else None,
            "scorecards": _scorecards_of(result),
        }

    def _disk_snapshot(self, run_dir: Path) -> dict[str, Any] | None:
        """Rebuild a snapshot for a run completed outside this process (CLI,
        a previous boot) from its ledger — the decision trail is the record."""
        import json as _json

        ledger_file = run_dir / "ledger.jsonl"
        if not ledger_file.exists():
            return None
        try:
            entries = [_json.loads(l) for l in ledger_file.read_text().splitlines() if l]
        except (OSError, ValueError):
            return None
        target = survivor = None
        verdicts: dict[str, str] = {}
        cards: dict[str, dict[str, Any]] = {}
        status = None
        verdict = None
        note = ""
        for e in entries:
            det = e.get("detail", {})
            kind = e["kind"]
            if kind == "intake.signals":
                target = det.get("target")
            elif kind == "coroner.scorecard":
                cards[det.get("candidate", "?")] = {
                    "candidate": det.get("candidate"),
                    "identical_pct": det.get("identical_pct"),
                    "api_diff": det.get("api_diff"),
                    "examples": det.get("examples"),
                    "containment": det.get("containment"),
                }
            elif kind == "gate.verdict":
                verdicts[det.get("candidate", "?")] = det.get("verdict")
            elif kind == "gate.survivor":
                survivor = det.get("survivor")
                verdict = det.get("verdict")
            elif kind == "exhume.refused":
                status, verdict = "refused", "SUSPICIOUS"
                note = det.get("note") or note
            elif kind == "intake.rejected":
                status = "rejected"
                note = det.get("reason") or note
            elif kind == "consent.denied":
                status = "declined"
                note = det.get("note") or "consent denied — nothing shipped"
            elif kind == "gate.shelved":
                v = det.get("verdict")
                status = {"NEEDS_CHANGES": "needs-changes",
                          "INCONCLUSIVE": "inconclusive"}.get(v, "needs-changes")
                verdict = v or verdict
                note = det.get("note") or note
            elif kind == "dependency.down":
                status = "unavailable"
                note = det.get("error") or note
        for cand, card in cards.items():
            card["verdict"] = verdicts.get(cand)
        if status is None and survivor:
            status = "declined" if any(
                e["kind"] == "consent.declined" for e in entries) else "safe-to-fork"
        if status is None and entries:
            # the ledger ends without a verdict — an interrupted run is a real
            # thing (OOM, crash mid-séance) and it stays visible, not hidden
            status, verdict = "incomplete", None
            note = "run interrupted before the gate — no verdict exists"
        if status is None:
            return None
        return {
            "run_id": run_dir.name,
            "target": target,
            "state": "Done",
            "consent_pending": False,
            "result": {"status": status, "verdict": verdict, "survivor": survivor,
                       "note": note},
            "scorecards": list(cards.values()),
        }

    def _disk_snapshots(self) -> dict[str, dict[str, Any]]:
        if not self.runs_root or not self.runs_root.exists():
            return {}
        out: dict[str, dict[str, Any]] = {}
        for d in sorted(self.runs_root.iterdir()):
            if not d.is_dir():
                continue
            snap = self._disk_snapshot(d)
            if snap:
                out[d.name] = snap
        return out

    def list(self) -> list[dict[str, Any]]:
        with self._lock:
            ids = list(self._runs)
        snaps = {run_id: self.snapshot(run_id) for run_id in ids}
        for run_id, snap in self._disk_snapshots().items():
            snaps.setdefault(run_id, snap)  # in-memory (live state) wins
        # newest first — run ids carry their creation timestamp
        return [snaps[k] for k in sorted(snaps, reverse=True)]


def _scorecards_of(result: RunResult | None) -> list[dict[str, Any]]:
    if result is None:
        return []
    return [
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


# ---------------------------------------------------------------- app factory

CONSENT = ConsentBroker()


def create_app(runs_root: Path | None = None) -> FastAPI:
    app = FastAPI(title="Séance — Resurrection Console", version="0.1.0")
    bus = EventBus()
    manager = RunManager(bus, runs_root=runs_root)
    runs_root = runs_root or paths.runs_root()
    runs_root.mkdir(parents=True, exist_ok=True)  # fresh clone + serve: the /runs mount needs it

    def _track_state(ev: Event) -> None:
        if ev.kind == "crew.state":
            manager.set_state(ev.run_id, ev.data.get("state", ""))

    bus.subscribe(_track_state)

    @app.post("/api/revive")
    def revive(req: ReviveRequest) -> dict[str, Any]:
        eco = req.ecosystem or FixtureProvider().ecosystem_of(req.name) or "pypi"
        try:
            Ecosystem(eco)
        except ValueError:
            raise HTTPException(400, f"unknown ecosystem {eco}") from None
        run_id = manager.start(req.name, eco, req.examples, runs_root=runs_root)
        return {"run_id": run_id}

    @app.get("/api/runs")
    def runs() -> list[dict[str, Any]]:
        return manager.list()

    @app.get("/api/runs/{run_id}")
    def run(run_id: str) -> dict[str, Any]:
        return manager.snapshot(run_id)

    @app.post("/api/runs/{run_id}/consent")
    def consent(run_id: str, req: ConsentRequest) -> dict[str, Any]:
        if not CONSENT.answer(run_id, req.approved):
            raise HTTPException(409, "no consent pending for this run")
        return {"ok": True, "approved": req.approved}

    @app.get("/api/catalog")
    def catalog() -> list[dict[str, Any]]:
        return FixtureProvider().catalog()

    @app.get("/api/events")
    async def events(run_id: str | None = None) -> StreamingResponse:
        async def stream() -> AsyncIterator[str]:
            # replay the full history so a Console opened mid-séance catches up
            cursor = 0
            while True:
                history = bus.history()
                while cursor < len(history):
                    ev = history[cursor]
                    cursor += 1
                    if run_id and ev.run_id != run_id:
                        continue
                    yield f"data: {json.dumps(ev.as_dict())}\n\n"
                await asyncio.sleep(0.25)

        return StreamingResponse(stream(), media_type="text/event-stream")

    @app.get("/", response_class=HTMLResponse)
    def index() -> HTMLResponse:
        return (CONSOLE_DIR / "index.html").read_text()

    _PAGES = {"index.html", "console.html", "use-cases.html", "logs.html", "stack.html",
              "graveyard.html", "explorer.html", "mausoleum.html", "security.html", "fleet.html",
              "kiro.html"}
    _ASSETS = {"tokens.css", "app.js", "page.js", "drawer.js", "seed.json",
               "kiro-files.json", "kiro-activity.json"}

    @app.get("/{name}")
    def root_file(name: str) -> FileResponse:
        # pages + the three console assets, at bare relative names so the same
        # pages serve from FastAPI root, GitHub Pages root, or any subfolder
        if name in _PAGES:
            return FileResponse(CONSOLE_DIR / name, media_type="text/html",
                                headers={"Cache-Control": "no-cache"})
        if name in _ASSETS:
            return FileResponse(CONSOLE_DIR / name,
                                headers={"Cache-Control": "no-cache"})
        raise HTTPException(404, "no such page")

    app.mount("/static", StaticFiles(directory=CONSOLE_DIR), name="static")
    app.mount(
        "/runs",
        StaticFiles(directory=runs_root, html=True),
        name="runs",
    )
    return app
