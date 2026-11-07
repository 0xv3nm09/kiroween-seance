"""E-02 — the sneaky regression is caught (hidden scenario: "does it catch a
regression that looks harmless?").

candidate/b changes ONE character in a repr separator — "nothing can break".
Example-based review would pass it: every input still parses, every key/value
is right. The oracle kills it because observable output changed.
"""

from __future__ import annotations

from seance.gate import THETA, verdict
from seance.models import Ecosystem, Verdict
from tests.conftest import make_workflow


def test_e02_sneaky_candidate_is_killed(sandbox, runs_root):
    workflow = make_workflow("docopt", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: True)
    result = workflow.run()
    b = result.scorecards["candidate/b"]

    assert b.identical_pct < THETA, "the 'harmless' repr fix must fail the gate"
    assert b.api_diff == [], "it must be caught by BEHAVIOUR, not by the API diff"
    assert b.divergences, "the divergence table must show what changed"

    # and the gate is what killed it — verdict computed, not scripted
    assert verdict(b) is Verdict.NEEDS_CHANGES
    assert result.survivor == "candidate/c"


def test_e02_divergence_table_names_the_change(sandbox, runs_root):
    workflow = make_workflow("docopt", Ecosystem.PYPI, sandbox, runs_root, consent=lambda s, c: True)
    result = workflow.run()
    b = result.scorecards["candidate/b"]
    old_repr = b.divergences[0].old["out"]
    new_repr = b.divergences[0].new["out"]
    # old Dict.__repr__ puts a newline between items; the candidate's doesn't
    assert "\n" in old_repr and "\n" not in new_repr
