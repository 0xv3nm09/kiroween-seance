"""Event bus — Zone 3.

Every workflow step emits an event; subscribers are the CLI printer, the SSE
stream for the Resurrection Console, and (optionally) nothing else. Keep it
synchronous and dead simple.
"""

from __future__ import annotations

import threading
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from seance.provenance import utcnow


@dataclass(frozen=True)
class Event:
    run_id: str
    kind: str  # e.g. "crew.state", "seat.surgeon", "gate.verdict", "consent.required"
    seat: str  # which seat/control-plane component produced it
    message: str
    data: dict[str, Any] = field(default_factory=dict)
    ts: str = field(default_factory=utcnow)

    def as_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "kind": self.kind,
            "seat": self.seat,
            "message": self.message,
            "data": self.data,
            "ts": self.ts,
        }


Listener = Callable[[Event], None]


class EventBus:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._listeners: list[Listener] = []
        self._by_kind: dict[str, list[Listener]] = defaultdict(list)
        self._history: list[Event] = []

    def subscribe(self, fn: Listener, *, kinds: set[str] | None = None) -> None:
        with self._lock:
            if kinds is None:
                self._listeners.append(fn)
            else:
                for k in kinds:
                    self._by_kind[k].append(fn)

    def emit(self, event: Event) -> None:
        with self._lock:
            self._history.append(event)
            listeners = list(self._listeners) + list(self._by_kind[event.kind])
        for fn in listeners:
            fn(event)

    def history(self) -> list[Event]:
        with self._lock:
            return list(self._history)
