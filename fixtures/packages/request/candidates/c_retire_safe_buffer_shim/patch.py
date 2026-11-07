"""candidate/c · retire-safe-buffer-shim — the runtime jump, proven.

request required safe-buffer because Node < 4.5 had no stable Buffer API.
On Node 26 the platform Buffer IS what safe-buffer re-exports, so the shim
is dead weight from another era. Removing it must not move a single
observable byte — the oracle proves that, not the claim.
"""

from __future__ import annotations

from pathlib import Path

SHIM_LINES = [
    "var Buffer = require('safe-buffer').Buffer\n",
    "var Buffer = require('safe-buffer').Buffer\r\n",
]

ENGINES = """{
  "name": "request",
  "version": "2.88.2",
  "description": "Simplified HTTP request client (revived: runtime jump to Node 26).",
  "engines": {
    "node": ">=18"
  }
}
"""


def apply(tree) -> None:
    req_dir = tree / "node_modules" / "request"
    removed = 0
    for js in list(req_dir.glob("*.js")) + list((req_dir / "lib").glob("*.js")):
        text = js.read_text()
        for line in SHIM_LINES:
            if line in text:
                text = text.replace(line, "")
                removed += 1
        js.write_text(text)
    assert removed >= 2, f"expected at least 2 shim requires, removed {removed}"
    (req_dir / "package.json").write_text(ENGINES)
