"""Provenance ledger — Zone 3 (FR-10).

Append-only, hash-chained JSONL: every entry carries the sha256 of its
predecessor, so the chain is tamper-evident. Who/what/why for every state
transition and every decision — the ledger is what the evidence PR cites.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

GENESIS = "0" * 64


def utcnow() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _canonical(payload: dict[str, Any]) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)


@dataclass
class Ledger:
    path: Path
    prev_hash: str = GENESIS
    seq: int = 0

    @classmethod
    def for_run(cls, run_dir: Path) -> Ledger:
        run_dir.mkdir(parents=True, exist_ok=True)
        return cls(path=run_dir / "ledger.jsonl")

    def append(self, kind: str, actor: str, detail: dict[str, Any]) -> dict[str, Any]:
        entry = {
            "seq": self.seq,
            "ts": utcnow(),
            "kind": kind,
            "actor": actor,
            "detail": detail,
            "prev": self.prev_hash,
        }
        entry["hash"] = hashlib.sha256(_canonical(entry).encode()).hexdigest()
        with self.path.open("a") as fh:
            fh.write(_canonical(entry) + "\n")
        self.prev_hash = entry["hash"]
        self.seq += 1
        return entry

    def entries(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        return [json.loads(line) for line in self.path.read_text().splitlines() if line]

    def verify(self) -> bool:
        prev = GENESIS
        for entry in self.entries():
            claimed = entry["hash"]
            payload = {k: v for k, v in entry.items() if k != "hash"}
            if claimed != hashlib.sha256(_canonical(payload).encode()).hexdigest():
                return False
            if entry["prev"] != prev:
                return False
            prev = claimed
        return True

    def find(self, kind: str) -> list[dict[str, Any]]:
        return [e for e in self.entries() if e["kind"] == kind]

    def excerpt(self, limit: int = 12) -> list[dict[str, Any]]:
        """Compact tail for the evidence PR body."""
        return [
            {k: e[k] for k in ("seq", "ts", "kind", "actor")}
            for e in self.entries()[-limit:]
        ]


def approval_token(run_id: str, action: str, granted_by: str = "operator") -> dict[str, Any]:
    """The consent record appended on FR-10 approval."""
    return {
        "run_id": run_id,
        "action": action,
        "granted_by": granted_by,
        "granted_at": utcnow(),
        "token": hashlib.sha256(
            f"{run_id}:{action}:{granted_by}:{os.urandom(8).hex()}".encode()
        ).hexdigest()[:32],
    }
