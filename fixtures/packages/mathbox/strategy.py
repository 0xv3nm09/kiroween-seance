"""Input strategy for the mathbox behaviour oracle (fixture code — trusted).

Three input classes over {"expr": str, "malicious": bool}:
  - clean arithmetic: the surface the revival must hold byte-for-byte,
  - names & garbage: error-type parity (NameError / SyntaxError) must hold too,
  - malicious payloads: the introspection escape class (flagged malicious=True;
    never executed outside the sandbox, and harmless strings regardless —
    they only walk Python object attributes).

Deterministic: derandomize=True, database=None.
"""

from __future__ import annotations

import hypothesis.strategies as st

OPS = ["+", "-", "*", "/", "%", "//", "**"]
# Chained exponentiation (a ** b ** c) builds astronomically large integers —
# banned from multi-term expressions so the corpus can't hang the runner.
OPS_NOPOW = ["+", "-", "*", "/", "%", "//"]
LEAF_NUMBERS = ["0", "7", "42", "99", "3.5", "0.25", "2", "10"]
NAMES = ["x", "pi", "help"]  # eval/NameError parity
GARBAGE = ["1 +", "*3", "", ")", "1 2"]
PAYLOADS = [
    "().__class__.__name__",
    "(1).__class__.__name__",
    "().__class__.__bases__",
    "True.__class__.__name__",
    "__import__('os').getcwd()",
    "(lambda: 1)()",
]


def _clean() -> st.SearchStrategy[str]:
    leaf = st.sampled_from(LEAF_NUMBERS)
    return st.one_of(
        leaf,
        leaf.map(lambda n: f"({n})"),
        st.builds(lambda a, op, b: f"{a} {op} {b}", leaf, st.sampled_from(OPS), leaf),
        st.builds(
            lambda a, op, b, op2, c: f"{a} {op} {b} {op2} {c}",
            leaf, st.sampled_from(OPS_NOPOW), leaf, st.sampled_from(OPS_NOPOW), leaf,
        ),
        leaf.map(lambda n: f"-{n}"),
        st.builds(lambda a, op, b: f"-({a} {op} {b})", leaf, st.sampled_from(OPS), leaf),
    )


def _argv_like() -> st.SearchStrategy[str]:
    """Names & garbage: error-type parity (NameError / SyntaxError)."""
    return st.one_of(st.sampled_from(NAMES), st.sampled_from(GARBAGE))


def build_strategy() -> st.SearchStrategy[dict]:
    """Class-then-shape construction (not one_of): hypothesis's one_of biases
    branch selection, and the CVE payload class must not be left to sampling
    luck — flatmap over an explicit class draw gives every séance a real
    malicious slice. Every builder yields a RAW STRING here; the single outer
    map does the shaping (double-wrapped dicts once cost us a whole class)."""
    builders = {
        "clean": _clean,
        "error": _argv_like,
        "malicious": lambda: st.sampled_from(PAYLOADS),
    }
    klass = st.sampled_from(
        ["clean", "clean", "clean", "clean", "error", "error", "malicious", "malicious"]
    )
    return klass.flatmap(
        lambda k: builders[k]().map(lambda expr: {"expr": expr, "malicious": k == "malicious"})
    )
