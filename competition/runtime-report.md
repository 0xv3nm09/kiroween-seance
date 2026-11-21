# Séance — runtime verification report

Generated **2026-11-21T12:37:02+00:00** by `scripts/runtime_audit.py` — real ASGI transport, live engine worker, no mocks. Every page, endpoint, asset, and runtime flow called against the running app; JSON responses logged; errors scanned. Re-run to regenerate.

| call | verdict | detail |
|---|---|---|

## 1 · Pages & referenced assets (each page, each asset it loads)

| `GET /` | PASS | 200, anchor `Three beats you can reproduce` present |
| `  asset static/page.js` | PASS | 200 |
| `  asset static/tokens.css` | PASS | 200 |
| `  index.html: relative links only` | PASS | offenders: none |
| `GET /console.html` | PASS | 200, anchor `id="b-revive"` present |
| `  asset static/app.js` | PASS | 200 |
| `  asset static/page.js` | PASS | 200 |
| `  asset static/tokens.css` | PASS | 200 |
| `  console.html: relative links only` | PASS | offenders: none |
| `GET /use-cases.html` | PASS | 200, anchor `UC-8` present |
| `  asset static/page.js` | PASS | 200 |
| `  asset static/tokens.css` | PASS | 200 |
| `  use-cases.html: relative links only` | PASS | offenders: none |
| `GET /logs.html` | PASS | 200, anchor `id="run-data"` present |
| `  asset static/page.js` | PASS | 200 |
| `  asset static/tokens.css` | PASS | 200 |
| `  logs.html: relative links only` | PASS | offenders: none |
| `GET /stack.html` | PASS | 200, anchor `class="frmap"` present |
| `  asset static/page.js` | PASS | 200 |
| `  asset static/tokens.css` | PASS | 200 |
| `  stack.html: relative links only` | PASS | offenders: none |
| `GET /no-such-page.html → 404` | PASS | 404 |
| `GET /static/tokens.css` | PASS | 200, tokens present |

## 2 · Signals — the graveyard catalog

| `GET /api/catalog` | PASS | 11 rows, uniform shape, blast-radius sorted |
  *json log:* `["request", "istanbul", "mathbox", "fastify"]`

## 3 · Runtime flow — cold open (eco-less): refused before any execution

| `POST /api/revive evil-leftpad (no ecosystem)` | PASS | status=refused |
  *json log:* `{"run_id": "evil-leftpad-20261121-123702-ec8d06", "target": "npm:evil-leftpad", "status": "refused", "verdict": "SUSPICIOUS", "survivor": null, "scorecards": {}, "pr": null, "note": "5 exhume findings: canary-read, egress-raw, osv-mal, outside-write-js \u2014 the corpse was never executed (empty san …`
| `  verdict SUSPICIOUS` | PASS | SUSPICIOUS |
| `  note carries findings` | PASS | 5 exhume findings: canary-read, egress-raw, osv-mal, outside-write-js — the corpse was never executed (empty sandbox log |
| `  corpse never executed (empty log)` | PASS | 0 executions |

## 4 · Runtime flow — full séance with consent APPROVED

| `  consent gate reached (engine paused)` | PASS | FR-10 pause observed |
| `  POST consent approve` | PASS | 200 |
| `  safe-to-fork + survivor candidate/c` | PASS | safe-to-fork / candidate/c |
  *json log:* `{"run_id": "docopt-20261121-123703-43246b", "target": "pypi:docopt", "status": "safe-to-fork", "verdict": "SAFE_TO_FORK", "survivor": "candidate/c", "scorecards": {"candidate/a": 0.0, "candidate/b": 0.5, "candidate/c": 1.0}, "pr": "/Users/v3nm/Desktop/kiroween/scripts/.runtime-audit-runs/docopt-2026 …`
| `  evidence PR serves with all four artifacts` | PASS | 200; missing: none |
| `  hash-chained ledger verifies` | PASS | runs/docopt-20261121-123703-43246b |

## 5 · Runtime flow — consent DECLINED ships nothing

| `  declined, no PR, note explains` | PASS | declined |
  *json log:* `{"run_id": "docopt-20261121-123703-a7430f", "target": "pypi:docopt", "status": "declined", "verdict": "SAFE_TO_FORK", "survivor": "candidate/c", "scorecards": {"candidate/a": 0.0, "candidate/b": 0.5, "candidate/c": 1.0}, "pr": null, "note": "the proof passed, but consent was declined \u2014 no exter …`

## 6 · Runtime flow — unlisted package → dependency-down (pause, no fake)

| `  unavailable + reason on the record` | PASS | unavailable |
  *json log:* `{"run_id": "definitely-not-vendored-20261121-123704-d80427", "target": "pypi:definitely-not-vendored", "status": "unavailable", "verdict": null, "survivor": null, "scorecards": {}, "pr": null, "note": "registry/OSV unavailable after the retry budget: no fixture for pypi:definitely-not-vendored \u201 …`

## 7 · Error paths — every failure mode answers, none silent

| `POST revive with bogus ecosystem → 400` | PASS | 400 |
  *json log:* `{"detail": "unknown ecosystem cargo"}`
| `GET unknown run → 404` | PASS | 404 |
  *json log:* `{"detail": "unknown run does-not-exist"}`
| `POST consent without pending run → 409` | PASS | 409 |
  *json log:* `{"detail": "no consent pending for this run"}`
| `POST revive with empty name does not 500` | PASS | 200 |

## 8 · SSE — the event stream replays and streams

| `GET /api/events (streaming)` | PASS | 200 text/event-stream; charset=utf-8 |
| `  streamed 3 JSON events` | PASS | replay + validity |

## 9 · Statics — embedded proof snapshots + JS syntax

| `logs.html embedded JSON parses` | PASS | targets: ['docopt', 'request'] |
| `  both snapshot ledgers verify` | PASS |  |
| `node --check app.js` | PASS | exit 0 |
| `node --check page.js` | PASS | exit 0 |

## Verdict

**45/45 checks passed** — no runtime errors, no silent failures, no blank surfaces; every flow answers.

*Methodology: real ASGI HTTP via Starlette TestClient against the live app (engine worker thread included); runs created in a temp runs-root; ledgers re-verified by hash chain; JS syntax-checked; pages checked for anchor + asset + link-shape integrity. Browser-level visual verification is performed separately.
