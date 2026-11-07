"""Mathbox CLI — pretty-prints evaluated expressions.

Dead because its only dependency died: mathbox (0.4.1, unmaintained) is the
whole engine. This tool froze the day its dep froze. Fixture corpse for the
bottom-up graph revival (FR-09): revive mathbox first, prove it, then bring
this back on top of the PROVEN revival.
"""

import mathbox


def format_result(expr):
    """One-line human rendering: '<expr> = <repr>' or '<expr> !! <ErrorType>'."""
    try:
        return f"{expr} = {mathbox.evaluate(expr)!r}"
    except Exception as exc:  # noqa: BLE001 — the CLI renders errors, never raises
        return f"{expr} !! {type(exc).__name__}"
