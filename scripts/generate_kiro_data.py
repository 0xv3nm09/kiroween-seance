#!/usr/bin/env python3
"""Capture the real .kiro/ tree into console/kiro-files.json.

The Kiro-at-Work page reads this snapshot the same way every other page reads
seed.json: a committed capture of real artifacts, identical on a live server
and on GitHub Pages. Every file's *actual content* is included — the page is
a receipt, and the receipts are the files themselves.

Re-run after any .kiro/ edit:
    uv run python scripts/generate_kiro_data.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
KIRO = REPO / ".kiro"
OUT = REPO / "console" / "kiro-files.json"

# one-line role per known file — what the drawer header shows
ROLES = {
    ".kiro/specs/seance-revival/requirements.md":
        "EARS spec — FR-01…FR-14, the acceptance clauses the build was held to",
    ".kiro/specs/seance-revival/design.md":
        "design decisions — the four zones, the gate rule table, the oracle contract",
    ".kiro/specs/seance-revival/tasks.md":
        "task ledger — the build broken into tracked, checked-off tasks",
    ".kiro/steering/product.md":
        "steering — what Séance is for, in one page",
    ".kiro/steering/structure.md":
        "steering — repo layout and module boundaries",
    ".kiro/steering/tech.md":
        "steering — the stack rules (Python 3.12 + Node 26, frozen APIs)",
    ".kiro/hooks/external-write-guard.json":
        "hook — no external write (a PR) without the consent flow",
    ".kiro/hooks/hypothesis-determinism-check.json":
        "hook — keeps the PBT oracle derandomized and corpus-hashed",
    ".kiro/hooks/test-on-engine-edit.json":
        "hook — runs the test suite on every engine edit",
    ".kiro/settings/mcp.json":
        "MCP config — servers listed, deliberately disabled: the demo runs offline",
}

# the six capabilities the feature map links to (path → card id)
CAPABILITY = {
    "src/seance/crew/": "crew",
    "src/seance/seats/": "crew",
    ".kiro/specs/seance-revival/requirements.md": "specs",
    ".kiro/specs/seance-revival/design.md": "specs",
    ".kiro/specs/seance-revival/tasks.md": "specs",
    ".kiro/steering/product.md": "steering",
    ".kiro/steering/structure.md": "steering",
    ".kiro/steering/tech.md": "steering",
    ".kiro/hooks/external-write-guard.json": "hooks",
    ".kiro/hooks/hypothesis-determinism-check.json": "hooks",
    ".kiro/hooks/test-on-engine-edit.json": "hooks",
    ".kiro/settings/mcp.json": "mcp",
    "src/seance/oracle/differential.py": "pbt",
}


def main() -> int:
    if not KIRO.is_dir():
        print("no .kiro/ directory at the repo root", file=sys.stderr)
        return 1

    files = []
    for path in sorted(KIRO.rglob("*")):
        if not path.is_file() or path.name.startswith("."):
            continue
        rel = path.relative_to(REPO).as_posix()
        raw = path.read_bytes()
        try:
            content = raw.decode("utf-8")
        except UnicodeDecodeError:
            content = None  # binary: metadata only
        role = ROLES.get(rel)
        if role is None:
            role = "Kiro artifact"
        entry = {
            "path": rel,
            "role": role,
            "bytes": len(raw),
            "capability": next(
                (v for k, v in CAPABILITY.items() if rel.startswith(k) or rel == k),
                None,
            ),
        }
        if content is not None:
            entry["content"] = content
        files.append(entry)

    doc = {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "captured_from": ".kiro/ at the repo root — committed, not gitignored",
        "file_count": len(files),
        "total_bytes": sum(f["bytes"] for f in files),
        "files": files,
    }
    OUT.write_text(json.dumps(doc, indent=1) + "\n")
    print(f"wrote {OUT.relative_to(REPO)}: {len(files)} files, "
          f"{doc['total_bytes']} bytes of real Kiro artifacts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
