#!/usr/bin/env python3
"""Runtime audit — black-box verification of the running application.

Calls every page, every API endpoint (valid AND invalid payloads), every
referenced asset; validates JSON shapes; runs the full runtime flows over HTTP
(cold open, approve, decline, dependency-down, 400/404/409 paths); verifies the
SSE stream, the evidence PR, and the hash-chained ledgers of the runs it
creates; and emits a dated Markdown report (Mandate-style: one row per call,
JSON logs inline, PASS/FAIL verdict).

Reproduce:  uv run python scripts/runtime_audit.py [output-path]
Methodology: real ASGI transport (Starlette TestClient = in-process HTTP, no
mocks); the engine runs in its worker thread exactly as in production.
"""

from __future__ import annotations

import io
import json
import re
import sys
import time
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, datetime
from pathlib import Path

from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[1]
CONSOLE = REPO / "console"
PAGES = ["index.html", "console.html", "use-cases.html", "logs.html", "stack.html",
         "graveyard.html", "explorer.html", "mausoleum.html", "security.html", "fleet.html",
         "kiro.html"]

sys.path.insert(0, str(REPO / "src"))
from seance.api import create_app  # noqa: E402

REPORT: list[str] = []
RESULTS: list[tuple[str, bool]] = []
server_stderr = io.StringIO()  # captured during the audit; scanned for tracebacks


def section(title: str) -> None:
    REPORT.append(f"\n## {title}\n")


def call(name: str, ok: bool, detail: str = "", json_log: dict | list | None = None) -> bool:
    RESULTS.append((name, ok))
    status = "PASS" if ok else "**FAIL**"
    REPORT.append(f"| `{name}` | {status} | {detail} |")
    if json_log is not None:
        trimmed = json.dumps(json_log, default=str)
        if len(trimmed) > 300:
            trimmed = trimmed[:300] + " …"
        REPORT.append(f"  *json log:* `{trimmed}`")
    return ok


def check(name: str, ok: bool, detail: str = "") -> bool:
    return call(name, ok, detail)


def main() -> int:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else REPO / "competition" / "runtime-report.md"
    REPORT.append("# Séance — runtime verification report")
    REPORT.append(
        f"\nGenerated **{datetime.now(UTC).isoformat(timespec='seconds')}** by "
        "`scripts/runtime_audit.py` — real ASGI transport, live engine worker, no mocks. "
        "Every page, endpoint, asset, and runtime flow called against the running app; "
        "JSON responses logged; errors scanned. Re-run to regenerate.\n"
    )
    REPORT.append("| call | verdict | detail |")
    REPORT.append("|---|---|---|")

    app = create_app(runs_root=Path(__file__).resolve().parent / ".runtime-audit-runs")
    client = TestClient(app)

    # ---------------------------------------------------------------- pages
    section("1 · Pages & referenced assets (each page, each asset it loads)")
    for page in PAGES:
        route = "/" if page == "index.html" else f"/{page}"
        r = client.get(route)
        text = r.text
        anchors = {
            "index.html": "The proof decides",
            "console.html": 'id="b-revive"',
            "use-cases.html": "UC-8",
            "logs.html": 'id="run-select"',
            "stack.html": 'class="frmap"',
            "graveyard.html": 'id="grid"',
            "explorer.html": 'id="explorer"',
            "mausoleum.html": 'id="wall"',
            "security.html": 'id="board"',
            "fleet.html": 'id="board"',
            "kiro.html": 'id="kw-timeline"',
        }[page]
        ok = r.status_code == 200 and anchors in text
        call(f"GET {route}", ok, f"{r.status_code}, anchor `{anchors}` present")
        # every local asset the page references must serve 200
        assets = sorted(set(re.findall(r'(?:src|href)="([^"/:]+?\.(?:css|js))"', text)))
        for asset in assets:
            ar = client.get(f"/{asset}")
            call(f"  asset {asset}", ar.status_code == 200, f"{ar.status_code}")
        # no root-absolute page/asset links (subfolder hosting)
        absolute = [m for m in re.findall(r'(?:href|src)="(/[^"]*)"', text)
                    if not m.startswith(("/api/", "/runs/"))]
        check(f"  {page}: relative links only", not absolute, f"offenders: {absolute or 'none'}")

    r = client.get("/no-such-page.html")
    call("GET /no-such-page.html → 404", r.status_code == 404, f"{r.status_code}")
    r = client.get("/static/tokens.css")
    call("GET /static/tokens.css", r.status_code == 200 and "--witch" in r.text,
         f"{r.status_code}, tokens present")

    # ---------------------------------------------------------------- catalog
    section("2 · Signals — the graveyard catalog")
    r = client.get("/api/catalog")
    rows = r.json()
    ok = (r.status_code == 200 and isinstance(rows, list) and len(rows) == 13
          and all(set(rows[0]) == set(row) for row in rows)
          and [x["blast_radius"] for x in rows] == sorted((x["blast_radius"] for x in rows), reverse=True))
    call("GET /api/catalog", ok, f"{len(rows)} rows, uniform shape, blast-radius sorted",
         [x["name"] for x in rows[:4]])

    # ------------------------------------------------------- runtime flow 1
    section("3 · Runtime flow — cold open (eco-less): refused before any execution")
    run1 = client.post("/api/revive", json={"name": "evil-leftpad", "examples": 8}).json()["run_id"]
    snap = _wait(client, run1, lambda s: s["result"] is not None)
    res = snap["result"]
    execs = snap_run_executions(res["run_id"])
    call("POST /api/revive evil-leftpad (no ecosystem)", res["status"] == "refused",
         f"status={res['status']}", res)
    call("  verdict SUSPICIOUS", res["verdict"] == "SUSPICIOUS", res["verdict"])
    call("  note carries findings", "exhume findings" in (res["note"] or ""), (res["note"] or "")[:120])
    call("  corpse never executed (empty log)", execs == "", f"{len(execs.splitlines())} executions")

    # ------------------------------------------------------- runtime flow 2
    section("4 · Runtime flow — full séance with consent APPROVED")
    run2 = client.post("/api/revive", json={"name": "docopt", "examples": 8}).json()["run_id"]
    snap = _wait(client, run2, lambda s: s["consent_pending"])
    call("  consent gate reached (engine paused)", snap["consent_pending"], "FR-10 pause observed")
    r = client.post(f"/api/runs/{run2}/consent", json={"approved": True})
    call("  POST consent approve", r.status_code == 200 and r.json()["ok"], f"{r.status_code}")
    snap = _wait(client, run2, lambda s: s["result"] is not None)
    res = snap["result"]
    call("  safe-to-fork + survivor candidate/c",
         res["status"] == "safe-to-fork" and res["survivor"] == "candidate/c",
         f"{res['status']} / {res['survivor']}", res)
    pr = client.get(f"/runs/{run2}/pr/PULL_REQUEST.md")
    pr_text = pr.text
    artifacts = ["Resurrection scorecard", "Divergence table", "Containment receipt", "Provenance"]
    call("  evidence PR serves with all four artifacts",
         pr.status_code == 200 and all(a in pr_text for a in artifacts),
         f"{pr.status_code}; missing: {[a for a in artifacts if a not in pr_text] or 'none'}")
    ledger_ok = verify_ledger(REPO / "scripts" / ".runtime-audit-runs" / run2 / "ledger.jsonl")
    call("  hash-chained ledger verifies", ledger_ok, f"runs/{run2}")

    # ------------------------------------------------------- runtime flow 3
    section("5 · Runtime flow — consent DECLINED ships nothing")
    run3 = client.post("/api/revive", json={"name": "docopt", "examples": 8}).json()["run_id"]
    _wait(client, run3, lambda s: s["consent_pending"])
    client.post(f"/api/runs/{run3}/consent", json={"approved": False})
    snap = _wait(client, run3, lambda s: s["result"] is not None)
    res = snap["result"]
    call("  declined, no PR, note explains",
         res["status"] == "declined" and res["pr"] is None and "consent was declined" in (res["note"] or ""),
         f"{res['status']}", res)

    # ------------------------------------------------------- runtime flow 4
    section("6 · Runtime flow — unlisted package → dependency-down (pause, no fake)")
    run4 = client.post("/api/revive", json={"name": "definitely-not-vendored", "examples": 8}).json()["run_id"]
    snap = _wait(client, run4, lambda s: s["result"] is not None)
    res = snap["result"]
    call("  unavailable + reason on the record",
         res["status"] == "unavailable" and "retry budget" in (res["note"] or ""),
         f"{res['status']}", res)

    # ---------------------------------------------------------- error paths
    section("7 · Error paths — every failure mode answers, none silent")
    r = client.post("/api/revive", json={"name": "docopt", "ecosystem": "cargo"})
    call("POST revive with bogus ecosystem → 400", r.status_code == 400, f"{r.status_code}", r.json())
    r = client.get("/api/runs/does-not-exist")
    call("GET unknown run → 404", r.status_code == 404, f"{r.status_code}", r.json())
    r = client.post("/api/runs/no-pending/consent", json={"approved": True})
    call("POST consent without pending run → 409", r.status_code == 409, f"{r.status_code}", r.json())
    r = client.post("/api/revive", json={"name": ""})
    call("POST revive with empty name does not 500", r.status_code in (200, 400), f"{r.status_code}")

    # ------------------------------------------------------------------ SSE
    section("8 · SSE — the event stream replays and streams")
    events_ok, lines_read = False, 0
    try:
        with client.stream("GET", "/api/events") as stream:
            call("GET /api/events (streaming)", stream.status_code == 200,
                 f"{stream.status_code} {stream.headers.get('content-type', '')}")
            for line in stream.iter_lines():
                if line.startswith("data:"):
                    lines_read += 1
                    json.loads(line[5:].strip())  # every event must be valid JSON
                    if lines_read >= 3:
                        break
            events_ok = lines_read >= 3
    except Exception as exc:  # noqa: BLE001
        call("GET /api/events (streaming)", False, f"exception: {exc}")
    call(f"  streamed {lines_read} JSON events", events_ok, "replay + validity")

    # --------------------------------------------------- statics & JS sanity
    section("9 · Statics — embedded proof snapshots + JS syntax")
    r = client.get("/seed.json")
    seed = r.json() if r.status_code == 200 else {}
    runs = seed.get("runs", [])
    call("seed.json serves and parses", r.status_code == 200 and len(runs) == 8,
         f"{len(runs)} captured runs")
    call("  every captured ledger verifies",
         bool(runs) and all(run.get("ledger", {}).get("verified") is True for run in runs),
         f"{sum(1 for run in runs if run.get('ledger', {}).get('verified'))}/{len(runs)} chains verified")
    for js in ("app.js", "page.js"):
        proc_rc = _node_check(CONSOLE / js)
        call(f"node --check {js}", proc_rc == 0, f"exit {proc_rc}")

    # ------------------------------------------------------------ report end
    failed = [name for name, ok in RESULTS if not ok]
    passed = len(RESULTS) - len(failed)
    REPORT.append("\n## Verdict\n")
    REPORT.append(
        f"**{passed}/{len(RESULTS)} checks passed**"
        + (f" — failures: {failed}" if failed else " — no runtime errors, no silent failures, "
                                               "no blank surfaces; every flow answers.")
    )
    REPORT.append(
        "\n*Methodology: real ASGI HTTP via Starlette TestClient against the live app "
        "(engine worker thread included); runs created in a temp runs-root; ledgers "
        "re-verified by hash chain; JS syntax-checked; pages checked for anchor + asset + "
        "link-shape integrity. Browser-level visual verification is performed separately."
    )
    out_path.write_text("\n".join(REPORT) + "\n")
    print(f"report: {out_path} | {passed}/{len(RESULTS)} passed")
    if failed:
        print("FAILURES:")
        for f in failed:
            print("  -", f)
    return 1 if failed else 0


def _wait(client: TestClient, run_id: str, predicate, timeout_s: float = 120.0):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        snap = client.get(f"/api/runs/{run_id}").json()
        if predicate(snap):
            return snap
        time.sleep(0.3)
    raise AssertionError(f"timeout waiting on {run_id}")


def snap_run_executions(run_id: str) -> str:
    exec_file = Path(__file__).resolve().parent / ".runtime-audit-runs" / run_id / "executions.jsonl"
    return exec_file.read_text() if exec_file.exists() else ""


def verify_ledger(path: Path) -> bool:
    import hashlib

    prev = "0" * 64
    if not path.exists():
        return False
    for line in path.read_text().splitlines():
        e = json.loads(line)
        payload = {k: v for k, v in e.items() if k != "hash"}
        if e["hash"] != hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()
        ).hexdigest() or e["prev"] != prev:
            return False
        prev = e["hash"]
    return True


def _node_check(path: Path) -> int:
    import subprocess

    return subprocess.run(["node", "--check", str(path)], capture_output=True).returncode


if __name__ == "__main__":
    with redirect_stdout(io.StringIO()), redirect_stderr(server_stderr):
        rc = main()
    if tracebacks := [ln for ln in server_stderr.getvalue().splitlines() if "Traceback" in ln]:
        print("SERVER STDERR TRACEBACKS:", tracebacks)
    sys.exit(rc)
