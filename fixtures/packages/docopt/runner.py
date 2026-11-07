"""Batch behaviour runner for the docopt oracle.

Runs INSIDE the sandbox (dummy or docker), for both the old corpse and each
candidate — the only difference is which package tree is mounted at <pkg_dir>.
Reads JSONL inputs on stdin, emits JSONL normalized observations on stdout.

Normalization contract (shared by both sides — see .kiro/specs design.md):
  success -> {"ok": true,  "out": repr(result)}        # repr is the observable
                                                        # surface a CLI would print
  failure -> {"ok": false, "err": {"type": ..., "msg": str}}

The oracle captures Dict(docopt's dict subclass) reprs — a candidate that
returns a plain dict, a SimpleNamespace, or renames an exception diverges.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


def load_docopt(pkg_dir: str):
    mod_path = Path(pkg_dir) / "docopt.py"
    spec = importlib.util.spec_from_file_location("corpse_docopt", mod_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # noqa: PTH - fixture code, trusted loader
    return module


def observe(docopt_mod, doc: str, argv: list[str]) -> dict:
    try:
        result = docopt_mod.docopt(doc, argv=argv, help=False, version=None)
        return {"ok": True, "out": repr(result)}
    except SystemExit as exc:  # DocoptExit subclasses SystemExit
        return {
            "ok": False,
            "err": {"type": type(exc).__name__, "msg": str(exc.message) if hasattr(exc, "message") else str(exc)},
        }
    except Exception as exc:  # noqa: BLE001 — any failure IS the observation
        return {"ok": False, "err": {"type": type(exc).__name__, "msg": str(exc)}}


def main() -> int:
    pkg_dir = sys.argv[1]
    inputs_source = sys.argv[2] if len(sys.argv) > 2 else "-"  # file path or stdin
    docopt_mod = load_docopt(pkg_dir)
    if inputs_source == "-":
        lines = sys.stdin.read().splitlines()
    else:
        lines = Path(inputs_source).read_text().splitlines()
    for line in lines:
        line = line.strip()
        if not line:
            continue
        payload = json.loads(line)
        observation = observe(docopt_mod, payload["doc"], payload["argv"])
        observation["i"] = payload["i"]
        print(json.dumps(observation, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
