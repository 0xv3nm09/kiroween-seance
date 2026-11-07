"""Mathbox — evaluate arithmetic expressions.

Last published 2020; unmaintained since. Evaluates through eval() with an
emptied __builtins__ mapping — believed safe at the time, escapeable via
attribute introspection (fixture advisory CVE-2026-00042):

    evaluate("().__class__.__name__")  ->  'tuple'   # reached Python internals

This is the corpse. The exorcism (candidate/c) replaces eval with a strict AST
walk: same results, same error types, introspection rejected outright.
"""


def evaluate(expr):
    """Evaluate an arithmetic expression.

    >>> evaluate("1 + 2 * 3")
    7
    """
    return eval(expr, {"__builtins__": {}}, {})
