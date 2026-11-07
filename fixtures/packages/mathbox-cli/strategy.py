"""Input strategy for the mathbox-cli oracle (fixture code — trusted).

The CLI renders any string, so the corpus spans the full surface: clean
arithmetic, names/garbage (error-parity through the renderer), and the
malicious payload class (whose divergence is inherited from the proven
mathbox revival and allow-listed as intended).
"""

from __future__ import annotations

import hypothesis.strategies as st

EXPRESSIONS = [
    # clean arithmetic
    "1 + 2", "7 * 6", "99 - 42", "10 / 4", "2 ** 8", "(1 + 2) * 3", "-5 + 9",
    "0.25 + 0.75", "42 // 5", "10 % 3", "3.5 * 2", "0 - 0",
    # names & garbage (error parity)
    "x", "pi", "help", "1 +", "*3", "", ")", "1 2",
    # the payload class (inherited intended fix)
    "().__class__.__name__", "True.__class__.__name__", "__import__('os').getcwd()",
]
MALICIOUS = {
    "().__class__.__name__", "True.__class__.__name__", "__import__('os').getcwd()",
}


def build_strategy() -> st.SearchStrategy[dict]:
    expr = st.sampled_from(EXPRESSIONS)
    return expr.map(lambda e: {"expr": e, "malicious": e in MALICIOUS})
