# Evidence — recorded runs

Everything in this directory is generated from live engine executions by
`scripts/record_benchmarks.py` — no hand-written numbers. Regenerate any time.

| File | What it holds |
|---|---|
| `runs-summary.json` | one entry per recorded run (id, use case, outcome, headline, duration) — Mandate evidence-pack shape |
| `stats.json` | aggregate counts: séances, safe-to-fork, refusals, declines, verified ledger chains |
| `usecases/UC-01..UC-12.json` | per-use-case evidence packs: real run records behind each UC |
| `health.json` | current engine health snapshot (tests, gate, sandbox, ledger) |

The recorded set spans the full lifecycle: the refused booby-trap (UC-08), the
docopt revival (UC-01), a declined consent (UC-05), the CVE exorcism (UC-02),
the Node-26 runtime jump (UC-03), a security-triage revive (UC-11), both nodes
of the bottom-up stack (UC-04), and a watch sweep (UC-12).

Verify a ledger yourself: `python3 -c` over `runs/<id>/ledger.jsonl` — each
entry hashes its payload and chains to the previous hash (genesis `0x64`).
See `benchmarks/` for the benchmark-view of the same runs.
