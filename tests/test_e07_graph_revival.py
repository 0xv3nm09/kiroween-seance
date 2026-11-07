"""E-07 — bottom-up graveyard revival (FR-09): each node proven before the one
that leans on it.

The mathbox-stack graph: mathbox (the dep) is revived and proven first; the
parent mathbox-cli is then proven ON TOP of the child's proven survivor — its
corpus runs with SEANCE_DEP_DIR pointing at the revived tree, while its oracle
and baseline self-check stay on the old (corpse) stack.
"""

from __future__ import annotations

from pathlib import Path

from seance.crew.graph import GraphReviveWorkflow
from seance.events import Event
from tests.conftest import FIXTURE_ROOT

GRAPHS = Path(__file__).resolve().parents[1] / "fixtures" / "graphs"


def _run(sandbox, runs_root, bus=None):
    graph = GraphReviveWorkflow(
        "mathbox-stack",
        sandbox=sandbox,
        bus=bus,
        runs_root=runs_root,
        consent=lambda s, c: True,
        graphs_dir=GRAPHS,
        fixture_root=FIXTURE_ROOT,
    )
    return graph.run()


def test_e07_whole_stack_survives(sandbox, runs_root):
    result = _run(sandbox, runs_root)
    assert result.status == "safe-to-fork"
    assert [n.ref.name for n in result.nodes] == ["mathbox", "mathbox-cli"]
    for node in result.nodes:
        assert node.status == "safe-to-fork"
        assert node.survivor == "candidate/c"


def test_e07_child_is_proven_before_parent_starts(sandbox, runs_root):
    """The FR-09 invariant, observed from the event stream: the child's Publish
    happens before the parent's Operate."""
    from seance.events import EventBus

    bus_events: list[Event] = []
    bus = EventBus()
    bus.subscribe(bus_events.append)
    result = _run(sandbox, runs_root, bus=bus)

    child_id = result.nodes[0].run_id
    parent_id = result.nodes[1].run_id
    child_publish = next(
        i for i, ev in enumerate(bus_events)
        if ev.run_id == child_id and ev.data.get("state") == "Publish"
    )
    parent_operate = next(
        i for i, ev in enumerate(bus_events)
        if ev.run_id == parent_id and ev.data.get("state") == "Operate"
    )
    assert child_publish < parent_operate


def test_e07_parent_proved_on_top_of_the_proven_child(sandbox, runs_root):
    """Behavioral proof of the handoff: the parent's survivor diverges from the
    old stack ONLY where the child's proven CVE fix flows through (the payload
    class renders as an error now) — never anywhere else."""
    result = _run(sandbox, runs_root)
    parent = result.nodes[1]
    card = parent.scorecards["candidate/c"]
    assert card.divergences == []  # nothing outside the payload class moved
    assert card.intended_fixes, "the inherited fix must show up as intended"
    for div in card.intended_fixes:
        assert div.input["malicious"] is True
        assert "_UnsafeExpression" in json_of(div.new)  # the revived child's verdict
    # and at least one payload previously LEAKED a result through the old stack
    assert any(" = " in json_of(d.old) for d in card.intended_fixes), (
        "the old stack must have rendered at least one payload's result"
    )


def json_of(obs) -> str:
    import json

    return json.dumps(obs)


def test_e07_failed_child_stops_the_stack(sandbox, runs_root, tmp_path):
    """Honest stop: nothing ships above a node that didn't prove."""
    import json

    broken = tmp_path / "broken-stack.json"
    broken.write_text(json.dumps({
        "name": "broken-stack",
        "root": "mathbox-cli",
        "order": ["no-such-package", "mathbox-cli"],
        "edges": {"mathbox-cli": ["no-such-package"]},
    }))
    graph = GraphReviveWorkflow(
        "broken-stack",
        sandbox=sandbox,
        runs_root=runs_root,
        consent=lambda s, c: True,
        graphs_dir=tmp_path,
        fixture_root=FIXTURE_ROOT,
    )
    result = graph.run()
    assert result.status == "unavailable"  # child's provider lookup fails
    assert [n.ref.name for n in result.nodes] == ["no-such-package"]  # parent never ran
