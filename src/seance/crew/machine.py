"""Crew state machine — explicit transitions, tools scoped per node.

    Intake → Reject            (alive/maintained)
    Intake → Exhume            (confirmed dead)
    Exhume → Refuse            (malicious, FR-14)
    Exhume → Excavate          (clean)
    Excavate → Operate         (oracle ready)
    Operate → Prove            (3 candidates, sandboxed)
    Prove → Gate               (scorecards)
    Gate → Operate             (all fail → retry, max 2)
    Gate → Consent             (survivor)
    Gate → Shelve              (no survivor / inconclusive)
    Consent → Publish          (approved, FR-10)
    Consent → Shelve           (declined)
    Publish → Done
    any registry/OSV outage → Unavailable   (dependency-down box: pause, ship nothing)

Global exit: consent withdrawal or hard failure → stop, log, no external write.
"""

from __future__ import annotations

from enum import StrEnum


class State(StrEnum):
    INTAKE = "Intake"
    REJECT = "Reject"
    EXHUME = "Exhume"
    REFUSE = "Refuse"
    EXCAVATE = "Excavate"
    OPERATE = "Operate"
    PROVE = "Prove"
    GATE = "Gate"
    CONSENT = "Consent"
    PUBLISH = "Publish"
    SHELVE = "Shelve"
    DONE = "Done"
    UNAVAILABLE = "Unavailable"


# Allowed transitions — the workflow asserts every hop against this table.
TRANSITIONS: dict[State, set[State]] = {
    State.INTAKE: {State.REJECT, State.EXHUME, State.UNAVAILABLE},
    State.EXHUME: {State.REFUSE, State.EXCAVATE},
    State.EXCAVATE: {State.OPERATE, State.UNAVAILABLE},
    State.OPERATE: {State.PROVE, State.UNAVAILABLE},
    State.PROVE: {State.GATE, State.UNAVAILABLE},
    State.GATE: {State.OPERATE, State.CONSENT, State.SHELVE},
    State.CONSENT: {State.PUBLISH, State.SHELVE},
    State.PUBLISH: {State.DONE},
    State.REJECT: {State.DONE},
    State.REFUSE: {State.DONE},
    State.SHELVE: {State.DONE},
    State.UNAVAILABLE: {State.DONE},
    State.DONE: set(),
}

TERMINAL = {State.DONE}
# Tools each node may use (documented contract). The workflow
# is the only writer of this mapping; it is asserted against in tests.
TOOLS_PER_NODE: dict[State, tuple[str, ...]] = {
    State.INTAKE: ("registry-read", "fs-read"),
    State.EXHUME: ("osv-read", "static-scan"),
    State.EXCAVATE: ("registry-read", "fs-read", "sandbox-run"),
    State.OPERATE: ("fs-write-branch", "patch"),
    State.PROVE: ("sandbox-run", "hypothesis"),
    State.GATE: (),  # no model; pure code
    State.CONSENT: (),  # no model; the human decides
    State.PUBLISH: ("github-write-behind-token", "fs-write-rundir"),
}


class TransitionError(RuntimeError):
    pass


def transition(current: State, nxt: State) -> State:
    allowed = TRANSITIONS[current]
    if nxt not in allowed:
        raise TransitionError(f"illegal crew transition {current.value} → {nxt.value}")
    return nxt
