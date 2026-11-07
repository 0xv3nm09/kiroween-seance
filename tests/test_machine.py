"""The crew state machine only walks legal transitions."""

from __future__ import annotations

import pytest

from seance.crew.machine import TOOLS_PER_NODE, TRANSITIONS, State, TransitionError, transition


def test_happy_path_transitions_are_legal():
    for a, b in [
        (State.INTAKE, State.EXHUME),
        (State.EXHUME, State.EXCAVATE),
        (State.EXCAVATE, State.OPERATE),
        (State.OPERATE, State.PROVE),
        (State.PROVE, State.GATE),
        (State.GATE, State.CONSENT),
        (State.CONSENT, State.PUBLISH),
        (State.PUBLISH, State.DONE),
    ]:
        assert transition(a, b) is b


def test_illegal_transitions_raise():
    with pytest.raises(TransitionError):
        transition(State.INTAKE, State.PUBLISH)
    with pytest.raises(TransitionError):
        transition(State.CONSENT, State.OPERATE)
    with pytest.raises(TransitionError):
        transition(State.DONE, State.INTAKE)


def test_every_state_has_an_exit_or_is_done():
    for state, allowed in TRANSITIONS.items():
        if state is State.DONE:
            assert allowed == set()
        else:
            assert allowed, f"{state} is a dead end"


def test_gate_node_has_no_model_tools():
    # Zone 3: the gate and the consent node are code + human, never a seat.
    assert TOOLS_PER_NODE[State.GATE] == ()
    assert TOOLS_PER_NODE[State.CONSENT] == ()
