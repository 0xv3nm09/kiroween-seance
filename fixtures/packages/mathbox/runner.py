"""Batch behaviour runner for the mathbox oracle.

Runs INSIDE the sandbox for the corpse and every candidate — the only
difference is which package tree is mounted at <pkg_dir>. Same normalization
contract as the docopt runner: success -> repr(result); failure -> error
type + message. Error-TYPE parity is part of the oracle (NameError must stay
NameError, SyntaxError must stay SyntaxError).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


def load_mathbox(pkg_dir: str):
    mod_path = Path(pkg_dir) / "mathbox.py"
    spec = importlib.util.spec_from_file_location("corpse_mathbox", mod_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def observe(mathbox_mod, expr: str) -> dict:
    try:
        result = mathbox_mod.evaluate(expr)
        return {"ok": True, "out": repr(result)}
    except Exception as exc:  # noqa: BLE001 — any failure IS the observation
        return {"ok": False, "err": {"type": type(exc).__name__, "msg": str(exc)}}


def main() -> int:
    pkg_dir = sys.argv[1]
    inputs_source = sys.argv[2] if len(sys.argv) > 2 else "-"
    mathbox_mod = load_mathbox(pkg_dir)
    if inputs_source == "-":
        lines = sys.stdin.read().splitlines()
    else:
        lines = Path(inputs_source).read_text().splitlines()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        payload = json.loads(line)
        observation = observe(mathbox_mod, payload["expr"])
        observation["i"] = payload["i"]
        print(json.dumps(observation, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
