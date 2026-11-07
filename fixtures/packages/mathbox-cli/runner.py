"""Batch behaviour runner for the mathbox-cli oracle.

The parent imports its dependency from the directory named by SEANCE_DEP_DIR —
the graph workflow points it at the corpse's own dependency for oracle capture,
and at the PROVEN revived child when scoring candidates (FR-09 mechanics).
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path


def load_parent(pkg_dir: str):
    dep_dir = os.environ["SEANCE_DEP_DIR"]
    sys.path.insert(0, dep_dir)
    spec = importlib.util.spec_from_file_location("corpse_mathbox_cli", Path(pkg_dir) / "mathbox_cli.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def observe(parent_mod, expr: str) -> dict:
    try:
        result = parent_mod.format_result(expr)
        return {"ok": True, "out": result}
    except Exception as exc:  # noqa: BLE001 — any failure IS the observation
        return {"ok": False, "err": {"type": type(exc).__name__, "msg": str(exc)}}


def main() -> int:
    pkg_dir = sys.argv[1]
    inputs_source = sys.argv[2] if len(sys.argv) > 2 else "-"
    parent_mod = load_parent(pkg_dir)
    if inputs_source == "-":
        lines = sys.stdin.read().splitlines()
    else:
        lines = Path(inputs_source).read_text().splitlines()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        payload = json.loads(line)
        observation = observe(parent_mod, payload["expr"])
        observation["i"] = payload["i"]
        print(json.dumps(observation, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
