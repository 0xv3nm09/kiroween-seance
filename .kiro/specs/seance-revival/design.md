# Séance — Design

This page pins the implementation decisions for this repo; the EARS
requirements live in requirements.md and the task state in tasks.md.

## The reliability spine

**Deterministic code owns the verdict; the model only does language.**

- Zone 2 (model seats — Archaeologist, Surgeon, Coroner) produce language artifacts:
  target reports, candidate patches, prose. They never decide.
- Zone 3 (control plane — sandbox, oracle, gate, ledger) is pure Python. No LLM, no
  network. `gate.verdict()` is a pure function over measured results.
- Demo mode (FR-13) scripts the *model's choices*, never the *results*: scripted seats
  choose strategies, but every candidate is really built, really run in the sandbox,
  really compared by the oracle harness.

## Module map (src/seance)

| Module | Zone | Owns |
|--------|------|------|
| `models.py` | 3 | dataclasses: PackageRef, Signals, OracleSpec, Candidate, Scorecard, Verdict, ContainmentReceipt |
| `gate.py` | 3 | the pure rule table (FR-06) |
| `provenance.py` | 3 | hash-chained append-only ledger (FR-10) |
| `events.py` | 3 | in-process event bus → CLI + SSE |
| `signals/` | 3→4 | dead-ness, blast radius, CVE/MAL signals; fixture provider (offline) + OSV client (live) |
| `sandbox/` | 3 | contained execution; DummySandbox (subprocess, canaries, limits, receipt) + DockerSandbox |
| `oracle/` | 3 | Hypothesis input generation (derandomized), batch differential comparison |
| `seats/` | 2 | the three seats; scripted implementations for demo mode behind a `Seat` protocol |
| `crew/` | 2+3 | state machine (§7.3) + the ReviveWorkflow |
| `api.py` | 1 | FastAPI + SSE for the Resurrection Console |
| `cli.py` | 1 | `seance revive` / `seance serve` |

## Key mechanics

1. **Oracle capture (FR-03).** The Archaeologist loads a target harness from
   `fixtures/packages/<name>/`: an input strategy + a batch runner script. Hypothesis
   generates a deterministic corpus (`derandomize=True`), the sandbox batch-runs the
   **old** version, outputs are normalized to JSON — that capture is the oracle.
2. **Candidate materialization (FR-04).** The Surgeon applies strategy patches to a
   fresh copy of the corpse per candidate. In live mode these come from the model; in
   demo mode from `candidates/<name>/patch.py` + `manifest.json`.
3. **Proof (FR-05).** The same corpus is batch-run against each candidate. Identical %
   = inputs where normalized outputs match, minus allow-listed intended fixes. API diff
   = AST public-surface comparison. Baseline check = replay the oracle against the
   corpse itself (if that fails → INCONCLUSIVE, E-09).
4. **Gate (FR-06).** `gate.verdict(scorecard)` — pure, no I/O, no model.
5. **Consent (FR-10).** The workflow pauses at `Consent`; publishing requires an
   approval token from the operator (CLI prompt, Console modal, or test double).
6. **Publish (FR-11).** Demo mode writes an evidence bundle (PR draft with scorecard,
   divergence table, containment receipt, provenance excerpt) to `runs/<run_id>/pr/`.
   GitHub MCP write happens only in live mode, behind the token.

## Sandbox contract

Every execution of corpse/candidate code goes through a `Sandbox.run()`:
- planted canary env vars (`SEANCE_CANARY_*`),
- wall-clock + output-size limits,
- egress attempt + canary-access + outside-write scanning → `ContainmentReceipt`,
- findings ⇒ SUSPICIOUS, never silent.

`DummySandbox` (subprocess with scrubbed env + scans) is the demo default;
`DockerSandbox` is the production backend (network-off, pid/memory caps).
