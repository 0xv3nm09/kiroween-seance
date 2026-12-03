"""Console statics under test: the five-page set must stay coherent — pages
present, shared assets referenced, the embedded proof snapshots parse and their
ledgers verify. These are the files judges (and GitHub Pages) actually serve.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from seance.api import create_app

CONSOLE = Path(__file__).resolve().parents[1] / "console"
PAGES = ["index.html", "console.html", "use-cases.html", "logs.html", "stack.html",
         "graveyard.html", "explorer.html", "mausoleum.html", "security.html", "fleet.html",
         "kiro.html"]


def test_all_five_pages_exist_and_share_the_stylesheet():
    for page in PAGES:
        text = (CONSOLE / page).read_text()
        assert 'tokens.css' in text, f"{page} must link the shared stylesheet (bare relative)"
        assert "kiroween 2026" in text.lower() or "séance" in text.lower()
    assert (CONSOLE / "tokens.css").exists()
    assert (CONSOLE / "app.js").exists()
    assert (CONSOLE / "page.js").exists()


def test_links_are_relative_for_subfolder_hosting():
    """Pages must work under a project subfolder (e.g. username.github.io/repo/):
    page + asset links relative; only /api and /runs stay absolute (live engine).
    """
    import re

    for page in PAGES:
        text = (CONSOLE / page).read_text()
        for m in re.finditer(r'(?:href|src)="(/[^"]*)"', text):
            target = m.group(1)
            assert target.startswith(("/api/", "/runs/")), (
                f"{page}: root-absolute link {m.group(0)!r} breaks subfolder hosting"
            )


def test_live_console_carries_health_check_and_refusal_surface():
    text = (CONSOLE / "console.html").read_text()
    assert 'src="page.js?v=13"' in text  # the health-check badge driver
    assert "mapnode" in text  # clickable dependency map
    assert "FR-09 is built" in text  # no stale roadmap claim


def test_live_console_page_keeps_its_wiring():
    text = (CONSOLE / "console.html").read_text()
    for anchor in ("b-revive", "b-approve", "b-decline", "feed", "consent"):
        assert f'id="{anchor}"' in text
    assert 'src="app.js?v=13"' in text


def test_logs_page_is_selector_driven_and_seed_ledgers_verify():
    """Proof & Logs is a selector over seed.json's captured runs; the ledger
    facts live in the seed, so the page stays honest on Pages AND live."""
    text = (CONSOLE / "logs.html").read_text()
    assert 'id="run-select"' in text, "the dropdown selector must exist"
    assert "seed.json" in text and "downloadAudit" in text
    seed = json.loads((CONSOLE / "seed.json").read_text())
    assert len(seed["runs"]) == 8
    for run in seed["runs"]:
        led = run.get("ledger")
        assert led and led["verified"] is True, f"{run['target']}: ledger must verify"
        assert led["entries"] > 0 and led["head"]
        assert run["result"]["status"] in (
            "safe-to-fork", "declined", "needs-changes", "inconclusive", "refused")
    assert seed["runs"][0]["result"]["status"] == "refused"


def test_stack_page_maps_every_requirement():
    text = (CONSOLE / "stack.html").read_text()
    for fr in range(1, 15):
        assert f">{fr:02d}<" in text or f">{fr}<" in text, f"FR-{fr:02d} missing from the proof map"


def test_pages_served_by_the_api(tmp_path):
    client = TestClient(create_app(runs_root=tmp_path / "runs"))
    for page in ("", "console.html", "use-cases.html", "logs.html", "stack.html"):
        assert client.get(f"/{page}").status_code == 200
    assert client.get("/tokens.css").status_code == 200  # bare relative: Pages-safe


def test_engine_live_badge_endpoint_backs_the_pages(tmp_path):
    """page.js decides live-vs-static from /api/catalog — the contract the
    honest banner depends on."""
    client = TestClient(create_app(runs_root=tmp_path / "runs"))
    rows = client.get("/api/catalog").json()
    assert isinstance(rows, list) and rows


def test_seed_snapshot_exists_and_is_real():
    """The static fallback (GitHub Pages / cold-start judges): the Console's
    seed.json must exist, parse, and carry REAL captured runs — the cold-open
    refusal, a declined consent, two revivals, a NEEDS_CHANGES run and an
    INCONCLUSIVE run — so the interactive page tells the whole story (every
    verdict type) with the engine absent."""
    seed = json.loads((CONSOLE / "seed.json").read_text())
    assert len(seed["catalog"]) == 13
    statuses = [r["result"]["status"] for r in seed["runs"]]
    assert "refused" in statuses and "declined" in statuses
    assert "needs-changes" in statuses and "inconclusive" in statuses
    assert statuses.count("safe-to-fork") == 4  # docopt + request + both graph nodes
    for run in seed["runs"]:
        assert set(run) >= {"run_id", "target", "result", "scorecards"}
        if run["result"]["status"] == "refused":
            assert "never executed" in run["result"]["note"]
            assert run["result"]["verdict"] == "SUSPICIOUS"
        if run["result"]["status"] == "needs-changes":
            assert run["result"]["verdict"] == "NEEDS_CHANGES"
            assert run["result"]["survivor"] is None
        if run["result"]["status"] == "inconclusive":
            assert run["result"]["verdict"] == "INCONCLUSIVE"
        if run["result"]["survivor"]:
            assert run["result"]["survivor"] == "candidate/c"


def test_console_html_has_static_banner():
    text = (CONSOLE / "console.html").read_text()
    assert 'id="offline-banner"' in text
    assert 'src="page.js?v=13"' in text  # drives the badge + banner


def test_trace_drawer_component_present():
    text = (CONSOLE / "drawer.js").read_text()
    assert "SeanceTrace" in text and "trace=" in text  # deep-linking
    for page in ("graveyard.html", "explorer.html", "use-cases.html"):
        assert "drawer.js?v=13" in (CONSOLE / page).read_text()


def test_seed_has_proof_explorer_depth():
    seed = json.loads((CONSOLE / "seed.json").read_text())
    request_run = [r for r in seed["runs"] if r["result"]["target"] == "npm:request"][0]
    b = [c for c in request_run["scorecards"] if c["candidate"] == "candidate/b"][0]
    assert b["divergences"], "the sneaky candidate must carry its divergence evidence"
    div = b["divergences"][0]
    assert set(div) >= {"input", "old", "new", "classification"}
    # gate inputs exported for the rule-replay drawer
    for card in request_run["scorecards"]:
        assert {"suite_pass", "baseline_ok", "build_ok", "cve_closed"} <= set(card)
        assert card["verdict"] in {"SAFE_TO_FORK", "NEEDS_CHANGES", "SUSPICIOUS", "INCONCLUSIVE"}


def test_seed_carries_the_graph_stack():
    targets = [r["result"]["target"] for r in json.loads((CONSOLE / "seed.json").read_text())["runs"]]
    assert "pypi:mathbox" in targets and "pypi:mathbox-cli" in targets
    parent = [r for r in json.loads((CONSOLE / "seed.json").read_text())["runs"]
              if r["result"]["target"] == "pypi:mathbox-cli"][0]
    assert parent["result"]["status"] == "safe-to-fork"


def test_window_two_pages_and_seed_depth():
    for page, anchor in (("mausoleum.html", 'id="wall"'),
                         ("security.html", 'id="board"'),
                         ("fleet.html", 'id="board"')):
        text = (CONSOLE / page).read_text()
        assert anchor in text and "drawer.js?v=13" in text
    seed = json.loads((CONSOLE / "seed.json").read_text())
    # watch sweep embedded (real FR-12 output) — the fleet view's data
    states = [f["state"] for f in seed["watch"]["findings"]]
    assert "alive" in states and "still-dead" in states
    # catalog rows rich enough for the security board
    request_row = [c for c in seed["catalog"] if c["name"] == "request"][0]
    assert "CVE-2023-28155" in request_row["cve_ids"]
    assert request_row["summary"]


def test_uc14_audit_export_wired():
    text = (CONSOLE / "logs.html").read_text()
    assert "downloadAudit" in text and "UC-14 audit export" in text


def test_navigation_unified():
    """Landing-redesign guide: ONE sidebar nav for all 11 pages — grouped
    (Core / Fleet & Defense / Evidence & Spec) with nav-indicator active
    states; breadcrumb top-bars replace link strips; the console's surface
    tabs live in the page content, not the global rail."""
    for page in PAGES:
        text = (CONSOLE / page).read_text()
        assert 'class="rail-nav"' in text, f"{page}: new sidebar structure missing"
        assert 'nav-group-title' in text, f"{page}: nav groups missing"
        assert 'nav-indicator' in text, f"{page}: active indicators missing"
        assert text.count('class="nav-icon"') == 11, f"{page}: all 11 nav items need micro-icons"
        assert 'class="top-bar"' in text, f"{page}: breadcrumb top-bar missing"
        assert 'class="sitenav' not in text, f"{page}: old link strip must be gone"
    index = (CONSOLE / "index.html").read_text()
    assert 'nav-item active" href="index.html"' in index
    kiro = (CONSOLE / "kiro.html").read_text()
    assert 'nav-item active" href="kiro.html"' in kiro
    console = (CONSOLE / "console.html").read_text()
    assert 'nav-item active" href="console.html"' in console
    assert 'class="console-tabs"' in console  # surface tabs moved into content
    for group in ("Core", "Fleet &amp; Defense", "Evidence &amp; Spec"):
        assert group in index, f"group {group} missing"
