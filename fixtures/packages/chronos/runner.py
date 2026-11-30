"""Batch behaviour runner for the chronos oracle.

Runs INSIDE the sandbox for the corpse and every candidate — the only
difference is which package tree is mounted at <pkg_dir>. Same contract as
the other runners: success -> repr(result); failure -> error type + message.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


def load_chronos(pkg_dir: str):
    mod_path = Path(pkg_dir) / "chronos.py"
    spec = importlib.util.spec_from_file_location("corpse_chronos", mod_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def observe(chronos_mod, fmt: str) -> dict:
    try:
        result = chronos_mod.stamp(fmt)
        return {"ok": True, "out": repr(result)}
    except Exception as exc:  # noqa: BLE001 — any failure IS the observation
        return {"ok": False, "err": {"type": type(exc).__name__, "msg": str(exc)}}


def main() -> int:
    pkg_dir = sys.argv[1]
    inputs_source = sys.argv[2] if len(sys.argv) > 2 else "-"
    chronos_mod = load_chronos(pkg_dir)
    if inputs_source == "-":
        lines = sys.stdin.read().splitlines()
    else:
        lines = Path(inputs_source).read_text().splitlines()
    for line in lines:
        if not line.strip():
            continue
        rec = json.loads(line)
        obs = observe(chronos_mod, rec["fmt"])
        obs["i"] = rec["i"]
        print(json.dumps(obs, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
