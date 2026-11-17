"""CLI surface under test: --json machine-readable output, catalog, and the
flagless cold open through the real entry point (subprocess, not imported)."""

from __future__ import annotations

import json
import subprocess
import sys


def _cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "seance.cli", *args], capture_output=True, text=True, timeout=300
    )


def test_revive_json_emits_machine_readable_result():
    proc = _cli("revive", "fastify", "--json")
    assert proc.returncode == 1  # rejected targets exit non-zero
    data = json.loads(proc.stdout)
    assert data["target"] == "npm:fastify"
    assert data["status"] == "rejected"
    assert data["survivor"] is None


def test_cold_open_flagless_through_the_entrypoint():
    proc = _cli("revive", "evil-leftpad", "--json")
    data = json.loads(proc.stdout)
    assert data["status"] == "refused"
    assert data["verdict"] == "SUSPICIOUS"


def test_catalog_lists_all_fixtures():
    proc = _cli("catalog")
    assert proc.returncode == 0
    for name in ("request", "docopt", "mathbox", "mathbox-cli", "evil-leftpad"):
        assert name in proc.stdout
