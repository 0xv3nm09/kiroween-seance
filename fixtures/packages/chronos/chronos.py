"""chronos — tiny human-readable timestamp strings (fixture corpse).

The unmaintained "format a clock reading" micro-library: stamp() renders the
current wall clock in a caller-supplied shape. Its observable output embeds
the moment of evaluation, so two consecutive observations of the SAME input
are NEVER equal — the behaviour oracle cannot pin this corpse down.

That is the point: capture_oracle() records one batch, then the oracle
self-check re-runs the corpse and compares byte-for-byte. chronos fails that
self-check on every input, and the gate answers INCONCLUSIVE — "we cannot
tell whether a candidate changed anything" — instead of faking a verdict.
E-09's honesty rule, exercised end-to-end.
"""

from __future__ import annotations

import time

FMT_KEY = "ns"  # always rendered: nanoseconds since the epoch


def stamp(fmt: str = "{ns}") -> str:
    """Render the current instant in the requested shape.

    >>> isinstance(stamp(), str)
    True
    """
    ns = time.time_ns()
    return fmt.format(ns=ns, secs=ns // 1_000_000_000)
