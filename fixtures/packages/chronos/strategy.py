"""Input strategy for the chronos behaviour oracle (fixture code — trusted).

One input class: the caller's format shape. The rendered value itself is the
wall clock — deliberately non-reproducible between two oracle batches, which
is what drives the baseline self-check to fail and the gate to answer
INCONCLUSIVE. Deterministic corpus (derandomize=True, database=None): the
INPUTS are stable even though the corpse's outputs are not.
"""

from __future__ import annotations

import hypothesis.strategies as st

FORMATS = [
    "{ns}",
    "t={ns}",
    "{secs}",
    "epoch-{ns}",
    "[{secs}] {ns}",
]


def build_strategy() -> st.SearchStrategy[dict]:
    return st.sampled_from(FORMATS).map(lambda fmt: {"fmt": fmt})
